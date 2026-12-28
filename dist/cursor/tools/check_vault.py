#!/usr/bin/env python3
"""check_vault.py — Config-driven deterministic linter for a StudyStack learner vault.

Validates:
  1. study.config.json schema & subjects
  2. Per-subject profile.md (char cap, no ~~ strikethroughs, required sections,
     todo count cap, snapshot freshness/length/pointers) & append-only log.md header
  3. weakness-ledger.md (+ optional weakness-archive.md):
     - Total char cap & per-line length cap
     - Sequential non-duplicate IDs with matching #wNN anchors
     - Frictionless 0-5 mastery rubric (no 4/5 or 5/5 lingering in active tables
       unless marked 'target 5/5')
     - Active Focus Pool hard WIP caps (focus_pool_max, focus_per_subject_max),
       eligible levels (unlocated, 0/5-2/5 only), exact cross-check against subject
       tables, valid non-overdue due dates within horizon, and ZERO due dates on
       configured rest_weekdays
     - Closed / Merged table validation & valid merge destinations
     - Local relative file and #anchor link verification

Pure Python standard library. Exit code 0 = green; 1 = violations printed with Fix hints.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
import sys
import urllib.parse

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _paths import script_dir_label  # noqa: E402

_SCRIPT_DIR_LABEL = script_dir_label(__file__)

ACTIVE_LEVELS = {"unlocated", "待定位", "0/5", "1/5", "2/5", "3/5"}
FOCUS_ELIGIBLE_LEVELS = {"unlocated", "待定位", "0/5", "1/5", "2/5"}
GRADUATED_LEVELS = {"4/5", "5/5"}
VALID_CLOSED_LEVELS = ACTIVE_LEVELS | GRADUATED_LEVELS

WEEKDAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

REQUIRED_PROFILE_SECTIONS = ("Goals", "Strengths", "Recent Snapshots", "Active Todo")
PROFILE_GOALS_TITLES = ("Goals", "目标")
PROFILE_STRENGTHS_TITLES = ("Strengths", "优势", "能力画像")
PROFILE_SNAPSHOTS_TITLES = ("Recent Snapshots", "近期快照", "进度快照")
PROFILE_TODO_TITLES = ("Active Todo", "当前待办", "待办")
REQUIRED_PROFILE_SECTION_GROUPS = (
    PROFILE_GOALS_TITLES,
    PROFILE_STRENGTHS_TITLES,
    PROFILE_SNAPSHOTS_TITLES,
    PROFILE_TODO_TITLES,
)
LOG_HEADER_PREFIX = "> Append-only raw learning evidence log."
LOG_HEADER_PREFIXES = (
    LOG_HEADER_PREFIX,
    "> 只追加的原始学习证据日志。",
    "> 本文件是历史日志",
)

POINTER_RE = re.compile(
    r"(?:(?:log|日志)\s*\d{4}-\d{2}-\d{2}|(?:log|日志)\s*\d{2}-\d{2}|(?:ledger|台账|挂帐|弱项)\s*#\d+|#w\d+)",
    re.I,
)
DATE_ITEM_RE = re.compile(r"^- \**(\d{4}-\d{2}-\d{2})\**")
LINK_RE = re.compile(r"\[[^\]]+\]\(((?:[^()\n]+|\([^()\n]*\))+)\)")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MERGE_RE = re.compile(r"(?:merged\s*(?:->|into)|并入)\s*#(\d+)", re.I)

EXPECTED_SUBJECT_TABLE_HEADER = ("ID", "Target Skill", "Level", "Latest Evidence & Source", "Next Verification")
EXPECTED_FOCUS_TABLE_HEADER = ("Slot", "Subject", "Skill", "Level", "Next Action & Channel", "Target Date")
EXPECTED_CLOSED_TABLE_HEADER = ("ID", "Target Skill", "Level at Close", "Graduated Date or Merged Into", "Evidence")

ZH_SUBJECT_TABLE_HEADER = ("编号", "要会的动作", "当前等级", "最新证据与真源", "下次怎么验")
ZH_FOCUS_TABLE_HEADER = ("顺位", "科目", "弱项", "当前等级", "下一步与嵌入渠道", "目标日期")
ZH_CLOSED_TABLE_HEADER = ("编号", "动作", "当时等级", "销号日期或并入的编号", "验收或并号依据")
ZH_CLOSED_TABLE_HEADER_ALT = ("编号", "动作", "当时等级", "销号日期或并入的编号", "本科验收或并号依据")

SUBJECT_CANONICAL_KEYS = ("id", "skill", "level", "evidence", "next_check")
FOCUS_CANONICAL_KEYS = ("slot", "subject", "skill", "level", "next_action", "target_date")
CLOSED_CANONICAL_KEYS = ("id", "skill", "level", "closure", "evidence")

VALID_SUBJECT_TABLE_HEADERS = (EXPECTED_SUBJECT_TABLE_HEADER, ZH_SUBJECT_TABLE_HEADER)
VALID_FOCUS_TABLE_HEADERS = (EXPECTED_FOCUS_TABLE_HEADER, ZH_FOCUS_TABLE_HEADER)
VALID_CLOSED_TABLE_HEADERS = (
    EXPECTED_CLOSED_TABLE_HEADER,
    ZH_CLOSED_TABLE_HEADER,
    ZH_CLOSED_TABLE_HEADER_ALT,
)

FOCUS_SECTION_TITLES = ("Active Focus Pool", "当前主攻池")
CLOSED_SECTION_TITLES = ("Closed or Merged", "已销号或已并号")
ARCHIVE_SECTION_TITLES = ("Archived Closed or Merged", "已销号或已并号归档")


def is_zh_language(lang: str | None) -> bool:
    return str(lang or "").strip().lower().startswith("zh")


def preferred_headers(language: str | None) -> dict[str, tuple[str, ...]]:
    zh = is_zh_language(language)
    return {
        "subject": ZH_SUBJECT_TABLE_HEADER if zh else EXPECTED_SUBJECT_TABLE_HEADER,
        "focus": ZH_FOCUS_TABLE_HEADER if zh else EXPECTED_FOCUS_TABLE_HEADER,
        "closed": ZH_CLOSED_TABLE_HEADER if zh else EXPECTED_CLOSED_TABLE_HEADER,
    }


def load_config(root: Path) -> tuple[dict | None, list[str]]:
    cfg_file = root / "study.config.json"
    if not cfg_file.exists():
        return None, [f"config: missing {cfg_file.name}. Fix: run setup-study or init_vault.py to create study.config.json."]
    try:
        data = json.loads(cfg_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [f"config: invalid JSON in {cfg_file.name} ({exc}). Fix: repair JSON syntax."]
    errors: list[str] = []
    if data.get("mode") not in ("self", "companion"):
        errors.append("config: mode must be 'self' or 'companion'. Fix: set \"mode\" in study.config.json.")
    subjects = data.get("subjects")
    if not isinstance(subjects, list) or not subjects:
        errors.append("config: 'subjects' must be a non-empty list. Fix: add at least one subject object with slug and name.")
    else:
        seen_slugs = set()
        seen_names = set()
        for idx, sub in enumerate(subjects, 1):
            if not isinstance(sub, dict) or not sub.get("slug") or not sub.get("name"):
                errors.append(f"config: subjects[{idx}] needs 'slug' and 'name'. Fix: provide both fields.")
                continue
            slug = str(sub["slug"])
            name = str(sub["name"])
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
                errors.append(f"config: subject slug '{slug}' must be lowercase ASCII/digits/hyphens. Fix: rename slug.")
            if slug in seen_slugs:
                errors.append(f"config: duplicate subject slug '{slug}'. Fix: keep slugs unique.")
            if name in seen_names:
                errors.append(f"config: duplicate subject name '{name}'. Fix: keep display names unique.")
            seen_slugs.add(slug)
            seen_names.add(name)
    rhythm = data.get("rhythm", {})
    rest_days = rhythm.get("rest_weekdays", [])
    if not isinstance(rest_days, list) or any(not isinstance(d, int) or d < 0 or d > 6 for d in rest_days):
        errors.append("config: rhythm.rest_weekdays must be integers 0..6 (0=Mon..6=Sun). Fix: correct rest_weekdays.")
    if "planning" in data:
        try:
            start = date.fromisoformat(data["planning"]["start"])
            first = date.fromisoformat(data["planning"]["require_handoff_from"])
            if first < start:
                errors.append("config: planning.require_handoff_from precedes planning.start")
        except (KeyError, TypeError, ValueError):
            errors.append("config: planning needs start and require_handoff_from (YYYY-MM-DD)")
    return data, errors


def parse_sections(text: str) -> list[tuple[str, list[str]]]:
    out: list[tuple[str, list[str]]] = []
    cur, buf = "", []
    for line in text.splitlines():
        if line.startswith("## "):
            out.append((cur, buf))
            cur, buf = line[3:].strip(), []
        else:
            buf.append(line)
    out.append((cur, buf))
    return out


def find_section(secs: list[tuple[str, list[str]]], key: str) -> list[str] | None:
    key_l = key.lower()
    for heading, body in secs:
        if key_l in heading.lower():
            return body
    return None


def find_exact_section(secs: list[tuple[str, list[str]]], title: str) -> list[str] | None:
    title_l = title.lower()
    for heading, body in secs:
        h_l = heading.lower()
        if h_l == title_l or h_l.startswith(title_l + " (") or h_l.startswith(title_l + "（"):
            return body
    return None


def find_section_any(secs: list[tuple[str, list[str]]], keys: tuple[str, ...]) -> list[str] | None:
    for key in keys:
        body = find_section(secs, key)
        if body is not None:
            return body
    return None


def find_exact_section_any(secs: list[tuple[str, list[str]]], titles: tuple[str, ...]) -> list[str] | None:
    for title in titles:
        body = find_exact_section(secs, title)
        if body is not None:
            return body
    return None


def parse_list_items(body: list[str]) -> list[str]:
    items: list[str] = []
    cur: list[str] | None = None
    for line in body:
        if line.startswith("- "):
            if cur is not None:
                items.append("\n".join(cur))
            cur = [line]
        elif cur is not None and (line.startswith(" ") or line.startswith("\t")):
            cur.append(line)
        elif cur is not None and line.strip() == "":
            continue
        else:
            if cur is not None:
                items.append("\n".join(cur))
                cur = None
    if cur is not None:
        items.append("\n".join(cur))
    return items


def split_table_line(line: str) -> list[str]:
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:]]
    if cells and cells[-1] == "":
        cells.pop()
    return cells


def parse_table_header(body: list[str] | None) -> tuple[str, ...]:
    for line in body or []:
        if not line.startswith("|"):
            continue
        if re.fullmatch(r"\s*\|(?:\s*:?-+:?\s*\|)+\s*", line):
            continue
        cells = split_table_line(line)
        if cells:
            return tuple(cells)
    return ()


def parse_table_rows(body: list[str] | None) -> list[tuple[str, list[str]]]:
    rows: list[tuple[str, list[str]]] = []
    saw_header = False
    for line in body or []:
        if not line.startswith("|"):
            continue
        if re.fullmatch(r"\s*\|(?:\s*:?-+:?\s*\|)+\s*", line):
            continue
        cells = split_table_line(line)
        if not cells:
            continue
        if not saw_header:
            saw_header = True
            continue
        rows.append((line, cells))
    return rows


def parse_table_dicts(body: list[str] | None) -> list[dict[str, str]]:
    header = parse_table_header(body)
    if not header:
        return []
    out: list[dict[str, str]] = []
    for _, cells in parse_table_rows(body):
        if len(cells) < len(header):
            continue
        out.append(dict(zip(header, cells)))
    return out


def parse_canonical_table(
    body: list[str] | None,
    valid_headers: tuple[tuple[str, ...], ...],
    canonical_keys: tuple[str, ...],
) -> list[dict[str, str]]:
    header = parse_table_header(body)
    if not header or header not in valid_headers:
        return []
    out: list[dict[str, str]] = []
    for _, cells in parse_table_rows(body):
        if len(cells) < len(canonical_keys):
            continue
        out.append(dict(zip(canonical_keys, cells)))
    return out


_table_header = parse_table_header
_table_rows = parse_table_rows


def _has_anchor(target_text: str, frag: str) -> bool:
    if f'id="{frag}"' in target_text or f"id='{frag}'" in target_text:
        return True
    frag_norm = frag.strip().lower()
    for line in target_text.splitlines():
        if line.startswith("#"):
            heading = line.lstrip("# ").strip().lower()
            if heading == frag_norm:
                return True
            slug = re.sub(r"[^\w\u4e00-\u9fff\- ]+", "", heading)
            slug = re.sub(r"\s+", "-", slug)
            if slug == frag_norm:
                return True
    return False


def check_subject(root: Path, subject_cfg: dict, limits: dict, as_of: date, language: str = "en") -> list[str]:
    v: list[str] = []
    slug = subject_cfg["slug"]
    zh = is_zh_language(language)
    max_chars = int(subject_cfg.get("profile_max_chars", 12000))
    snapshot_max = int(limits.get("snapshot_max_chars", 180))
    stale_days = int(limits.get("snapshot_stale_days", 14))
    todo_max = int(limits.get("todo_max", 10))

    profile_path = root / slug / "profile.md"
    if not profile_path.exists():
        return [f"{slug}: missing {slug}/profile.md. Fix: run {_SCRIPT_DIR_LABEL}/init_vault.py or create profile.md."]

    text = profile_path.read_text(encoding="utf-8")
    if len(text) > max_chars:
        v.append(
            f"{slug}: profile.md is {len(text)} chars (cap {max_chars}). "
            f"Fix: move raw history into {slug}/log.md and prune old snapshots."
        )
    if "~~" in text:
        v.append(f"{slug}: profile.md contains ~~ strikethroughs. Fix: delete obsolete lines; history lives in {slug}/log.md.")

    secs = parse_sections(text)
    for group in REQUIRED_PROFILE_SECTION_GROUPS:
        if find_section_any(secs, group) is None:
            preferred = group[1] if zh else group[0]
            v.append(f"{slug}: profile.md missing section '## {preferred}'. Fix: add required heading ({' / '.join(group)}).")

    todo_body = find_section_any(secs, PROFILE_TODO_TITLES)
    if todo_body is not None:
        todos = parse_list_items(todo_body)
        if len(todos) > todo_max:
            v.append(f"{slug}: Active Todo has {len(todos)} items (cap {todo_max}). Fix: remove completed items or consolidate.")

    snap_body = find_section_any(secs, PROFILE_SNAPSHOTS_TITLES)
    if snap_body is not None:
        for item in parse_list_items(snap_body):
            head = item.splitlines()[0]
            m = DATE_ITEM_RE.match(head)
            if not m:
                v.append(f"{slug}: snapshot item must start with '- YYYY-MM-DD:': {head[:40]!r}. Fix: prefix with ISO date.")
                continue
            d_str = m.group(1)
            try:
                d = datetime.strptime(d_str, "%Y-%m-%d").date()
            except ValueError:
                v.append(f"{slug}: invalid snapshot date '{d_str}'. Fix: use a valid calendar date YYYY-MM-DD.")
                continue
            if d > as_of:
                v.append(f"{slug}: snapshot date {d_str} is in the future (as-of {as_of}). Fix: correct date.")
            elif (as_of - d).days > stale_days:
                v.append(
                    f"{slug}: snapshot {d_str} is older than {stale_days} days. "
                    f"Fix: delete from profile.md (full history stays in {slug}/log.md)."
                )
            if len(item) > snapshot_max:
                v.append(f"{slug}: snapshot {d_str} is {len(item)} chars (cap {snapshot_max}). Fix: tighten summary and keep details in log.md.")
            if not POINTER_RE.search(item):
                v.append(f"{slug}: snapshot {d_str} lacks source pointer (e.g. 'log {d_str}', '日志 {d_str}', or 'ledger #1'). Fix: add pointer.")

    log_path = root / slug / "log.md"
    if not log_path.exists():
        v.append(f"{slug}: missing {slug}/log.md. Fix: create append-only log.md with standard header.")
    else:
        non_empty = [ln.strip() for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not non_empty or not any(non_empty[0].startswith(prefix) for prefix in LOG_HEADER_PREFIXES):
            expected_prefix = LOG_HEADER_PREFIXES[1] if zh else LOG_HEADER_PREFIX
            v.append(f"{slug}: {slug}/log.md must start with '{expected_prefix}' (or '{LOG_HEADER_PREFIX}'). Fix: restore standard append-only header.")

    return v


def check_weakness_ledger(root: Path, config: dict, as_of: date) -> list[str]:
    v: list[str] = []
    limits = config.get("limits", {})
    weakness_limit = int(limits.get("weakness_max_chars", 15000))
    row_max = int(limits.get("weakness_row_max_chars", 240))
    focus_max = int(limits.get("focus_pool_max", 5))
    focus_sub_max = int(limits.get("focus_per_subject_max", 2))
    focus_horizon = int(limits.get("focus_horizon_days", 14))
    rest_weekdays = set(config.get("rhythm", {}).get("rest_weekdays", []))
    subject_names = [s["name"] for s in config.get("subjects", [])]

    ledger_path = root / "weakness-ledger.md"
    if not ledger_path.exists():
        return [f"weakness-ledger: missing weakness-ledger.md. Fix: run {_SCRIPT_DIR_LABEL}/init_vault.py."]

    text = ledger_path.read_text(encoding="utf-8")
    if len(text) > weakness_limit:
        v.append(
            f"weakness-ledger: total length {len(text)} chars exceeds cap {weakness_limit}. "
            f"Fix: roll older closed rows into weakness-archive.md."
        )

    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+", stripped):
            continue
        if len(raw) > row_max:
            v.append(
                f"weakness-ledger: line {lineno} is {len(raw)} chars (cap {row_max}). "
                f"Fix: keep only concise state & link here; move details to <subject>/log.md."
            )

    secs = parse_sections(text)
    pref_headers = preferred_headers(config.get("language"))
    zh = is_zh_language(config.get("language"))
    seen_ids: set[int] = set()
    active_ids: set[int] = set()
    id_info: dict[int, tuple[str, str, str]] = {}

    for subj in subject_names:
        body = find_exact_section(secs, subj)
        if body is None:
            v.append(f"weakness-ledger: missing subject section '## {subj}'. Fix: add section matching study.config.json.")
            continue
        if _table_header(body) not in VALID_SUBJECT_TABLE_HEADERS:
            v.append(
                f"weakness-ledger: '{subj}' table header mismatch. "
                f"Fix: use exact columns {pref_headers['subject']} (or EN/ZH standard header)."
            )
        for raw, cells in _table_rows(body):
            if not cells[0].isdecimal():
                v.append(f"weakness-ledger: '{subj}' has non-numeric ID '{cells[0]}'. Fix: use positive integer IDs.")
                continue
            num = int(cells[0])
            if cells[0] != str(num):
                v.append(f"weakness-ledger: '{subj}' ID '{cells[0]}' has leading zero. Fix: write '{num}'.")
                continue
            if len(cells) != 5:
                v.append(f"weakness-ledger: #{num} has {len(cells)} columns (expected 5). Fix: align Markdown table pipes.")
                continue
            if num in seen_ids:
                v.append(f"weakness-ledger: duplicate ID #{num}. Fix: keep IDs globally unique.")
            seen_ids.add(num)
            active_ids.add(num)

            anchor_id = f"w{num:02d}"
            anchor = f'<a id="{anchor_id}"></a>'
            if anchor not in cells[1]:
                v.append(f"weakness-ledger: #{num} missing anchor {anchor}. Fix: prepend {anchor} before bold skill title.")
            stray = [aid for aid in re.findall(r'id="(w\d+)"', raw) if aid != anchor_id]
            if stray:
                v.append(f"weakness-ledger: #{num} has mismatched anchor {stray}. Fix: use {anchor_id}.")

            m_title = re.search(r"\*\*([^*]+)\*\*", cells[1])
            bold_title = m_title.group(1).strip() if m_title else ""
            if not bold_title:
                v.append(f"weakness-ledger: #{num} missing **bold skill title**. Fix: wrap skill name in **...**.")

            lvl = cells[2].strip("* `")
            if lvl == "4/5":
                if (
                    "target 5/5" not in cells[4].lower()
                    and "目标 5/5" not in cells[4]
                    and "目标5/5" not in cells[4]
                ):
                    closed_heading = CLOSED_SECTION_TITLES[1] if zh else CLOSED_SECTION_TITLES[0]
                    v.append(
                        f"weakness-ledger: #{num} reached 4/5 and must graduate. "
                        f"Fix: move #{num} to '## {closed_heading}' (or note 'target 5/5' / '目标 5/5' if explicitly pushing to 5/5)."
                    )
            elif lvl == "5/5":
                closed_heading = CLOSED_SECTION_TITLES[1] if zh else CLOSED_SECTION_TITLES[0]
                v.append(f"weakness-ledger: #{num} reached 5/5. Fix: move #{num} to '## {closed_heading}'.")
            elif lvl not in ACTIVE_LEVELS:
                v.append(
                    f"weakness-ledger: #{num} invalid level '{lvl}'. "
                    f"Fix: use exact rubric value from {sorted(ACTIVE_LEVELS)}."
                )

            if not cells[3].strip() or not LINK_RE.search(cells[3]):
                v.append(f"weakness-ledger: #{num} missing evidence source link. Fix: link to <subject>/ledger.md or log.md.")
            if not cells[4].strip():
                v.append(f"weakness-ledger: #{num} missing 'Next Verification' plan. Fix: state how it will be verified next.")
            id_info[num] = (subj, lvl, bold_title)

    # Active Focus Pool checks
    focus_body = find_exact_section_any(secs, FOCUS_SECTION_TITLES)
    if focus_body is None:
        focus_heading = FOCUS_SECTION_TITLES[1] if zh else FOCUS_SECTION_TITLES[0]
        v.append(f"weakness-ledger: missing section '## {focus_heading}'. Fix: add the WIP-capped focus table.")
    else:
        if _table_header(focus_body) not in VALID_FOCUS_TABLE_HEADERS:
            v.append(
                f"weakness-ledger: Active Focus Pool header mismatch. "
                f"Fix: use exact columns {pref_headers['focus']} (or EN/ZH standard header)."
            )
        focus_rows = _table_rows(focus_body)
        if len(focus_rows) > focus_max:
            v.append(
                f"weakness-ledger: Active Focus Pool has {len(focus_rows)} items (WIP cap {focus_max}). "
                f"Fix: swap lower-urgency items back to subject tables."
            )
        if active_ids and any(lvl in FOCUS_ELIGIBLE_LEVELS for _, lvl, _ in id_info.values()) and len(focus_rows) == 0:
            v.append("weakness-ledger: Active Focus Pool is empty while eligible bottlenecks exist. Fix: promote 1+ priority item.")

        subj_counts: dict[str, int] = {}
        focus_seen: set[int] = set()
        for idx, (_, cells) in enumerate(focus_rows, 1):
            if len(cells) != 6:
                v.append(f"weakness-ledger: Focus row {idx} has {len(cells)} columns (expected 6). Fix: align columns.")
                continue
            slot = cells[0]
            valid_slots = (f"Focus {idx}", f"主攻{idx}")
            if slot not in valid_slots:
                expected_slot = valid_slots[1] if zh else valid_slots[0]
                v.append(
                    f"weakness-ledger: Focus row {idx} slot '{slot}' must be '{expected_slot}' "
                    f"(accepted: '{valid_slots[0]}' / '{valid_slots[1]}'). Fix: renumber sequentially."
                )
            subj = cells[1]
            if subj not in subject_names:
                v.append(f"weakness-ledger: {slot} subject '{subj}' not in study.config.json subjects {subject_names}. Fix: align name.")
            subj_counts[subj] = subj_counts.get(subj, 0) + 1

            lvl = cells[3].strip("* `")
            if lvl not in FOCUS_ELIGIBLE_LEVELS:
                v.append(
                    f"weakness-ledger: {slot} level '{lvl}' not allowed in Focus Pool. "
                    f"Fix: only unlocated/待定位 and 0/5-2/5 belong in Focus Pool; verify 3/5 items in mixed practice."
                )

            m_link = re.fullmatch(r"\[#(\d+)\s+([^\]]+)\]\(#(w\d+)\)", cells[2].strip())
            if not m_link:
                v.append(f"weakness-ledger: {slot} skill link must use '[#ID Title](#wNN)'. Fix: update link format.")
            else:
                fid = int(m_link.group(1))
                link_title = m_link.group(2).strip()
                anchor_ref = m_link.group(3)
                if fid in focus_seen:
                    v.append(f"weakness-ledger: Focus Pool lists #{fid} twice. Fix: remove duplicate slot.")
                focus_seen.add(fid)
                if anchor_ref != f"w{fid:02d}":
                    v.append(f"weakness-ledger: {slot} anchor #{anchor_ref} mismatches #{fid}. Fix: use #w{fid:02d}.")
                if fid not in id_info:
                    v.append(f"weakness-ledger: {slot} points to #{fid}, which is not in active subject tables. Fix: add or swap out.")
                else:
                    actual_subj, actual_lvl, actual_title = id_info[fid]
                    if subj != actual_subj:
                        v.append(f"weakness-ledger: {slot} subject '{subj}' != #{fid} subject '{actual_subj}'. Fix: sync subject.")
                    if lvl != actual_lvl:
                        v.append(f"weakness-ledger: {slot} level '{lvl}' != #{fid} table level '{actual_lvl}'. Fix: sync level.")
                    if actual_title and link_title != actual_title:
                        v.append(f"weakness-ledger: {slot} title differs from #{fid} subject row. Fix: sync bold title.")

            raw_date = cells[5].strip("* `")
            if not ISO_DATE_RE.match(raw_date):
                v.append(f"weakness-ledger: {slot} target date '{raw_date}' must be YYYY-MM-DD. Fix: use ISO date.")
            else:
                try:
                    due = datetime.strptime(raw_date, "%Y-%m-%d").date()
                    if due < as_of and not (config.get("planning") and as_of >= date.fromisoformat(config["planning"]["start"])):
                        v.append(f"weakness-ledger: {slot} target date {raw_date} is overdue (as-of {as_of}). Fix: reschedule or reconcile.")
                    elif due > as_of + timedelta(days=focus_horizon):
                        v.append(
                            f"weakness-ledger: {slot} target date {raw_date} exceeds {focus_horizon}-day horizon. "
                            f"Fix: pull into current scheduling window or move out of Focus Pool."
                        )
                    if due.weekday() in rest_weekdays:
                        day_name = WEEKDAY_NAMES[due.weekday()]
                        v.append(
                            f"weakness-ledger: {slot} target date {raw_date} falls on {day_name} (configured rest day). "
                            f"Fix: move target date off rest_weekdays {sorted(rest_weekdays)}."
                        )
                except ValueError:
                    v.append(f"weakness-ledger: {slot} target date '{raw_date}' is not a valid calendar date. Fix: correct date.")

        for subj, cnt in subj_counts.items():
            if cnt > focus_sub_max:
                v.append(
                    f"weakness-ledger: Focus Pool has {cnt} items for '{subj}' (per-subject cap {focus_sub_max}). "
                    f"Fix: demote lower-priority item."
                )

    # Closed or Merged validation
    closed_body = find_exact_section_any(secs, CLOSED_SECTION_TITLES)
    merge_targets: list[tuple[int, int]] = []
    graduated_ids: set[int] = set()

    def _validate_closed(body: list[str], label: str) -> None:
        if _table_header(body) not in VALID_CLOSED_TABLE_HEADERS:
            v.append(
                f"weakness-ledger: {label} header mismatch. "
                f"Fix: use exact columns {pref_headers['closed']} (or EN/ZH standard header)."
            )
        for raw, cells in _table_rows(body):
            if not cells[0].isdecimal():
                v.append(f"weakness-ledger: {label} non-numeric ID '{cells[0]}'. Fix: use integer ID.")
                continue
            num = int(cells[0])
            if cells[0] != str(num):
                v.append(f"weakness-ledger: {label} ID '{cells[0]}' has leading zero. Fix: write '{num}'.")
                continue
            if len(cells) != 5:
                v.append(f"weakness-ledger: {label} #{num} has {len(cells)} columns (expected 5). Fix: align pipes.")
                continue
            if num in seen_ids:
                v.append(f"weakness-ledger: {label} duplicate ID #{num}. Fix: remove duplicate.")
            seen_ids.add(num)
            anchor_id = f"w{num:02d}"
            anchor = f'<a id="{anchor_id}"></a>'
            if anchor not in cells[1]:
                v.append(f"weakness-ledger: {label} #{num} missing anchor {anchor}. Fix: keep historical anchor.")
            lvl = cells[2].strip("* `")
            if lvl not in VALID_CLOSED_LEVELS:
                v.append(f"weakness-ledger: {label} #{num} invalid level '{lvl}'. Fix: use rubric state.")
            if not cells[4].strip() or not LINK_RE.search(cells[4]):
                v.append(f"weakness-ledger: {label} #{num} missing evidence link. Fix: link to graduation or merge record.")
            closure = cells[3].strip("* `")
            m_merge = MERGE_RE.fullmatch(closure)
            if m_merge:
                merge_targets.append((num, int(m_merge.group(1))))
            elif ISO_DATE_RE.match(closure):
                try:
                    closed_dt = datetime.strptime(closure, "%Y-%m-%d").date()
                    if closed_dt > as_of:
                        v.append(f"weakness-ledger: {label} #{num} closed date {closure} is in the future. Fix: correct date.")
                except ValueError:
                    v.append(f"weakness-ledger: {label} #{num} closed date '{closure}' invalid. Fix: use valid YYYY-MM-DD.")
                if lvl not in GRADUATED_LEVELS:
                    v.append(
                        f"weakness-ledger: {label} #{num} closed at '{lvl}' (< 4/5) without merging. "
                        f"Fix: graduate only at 4/5 or 5/5, or mark 'merged -> #NN' / '并入 #NN'."
                    )
                else:
                    graduated_ids.add(num)
            else:
                v.append(
                    f"weakness-ledger: {label} #{num} closure '{closure}' invalid. "
                    f"Fix: write YYYY-MM-DD (if graduated) or 'merged -> #NN' / '并入 #NN'."
                )

    if closed_body is None:
        closed_heading = CLOSED_SECTION_TITLES[1] if zh else CLOSED_SECTION_TITLES[0]
        v.append(f"weakness-ledger: missing section '## {closed_heading}'. Fix: add closed/merged tracking table.")
    else:
        _validate_closed(closed_body, "Closed or Merged")

    archive_path = root / "weakness-archive.md"
    archive_text = ""
    if archive_path.exists():
        archive_text = archive_path.read_text(encoding="utf-8")
        archive_secs = parse_sections(archive_text)
        archive_body = find_exact_section_any(archive_secs, ARCHIVE_SECTION_TITLES)
        if archive_body is None:
            archive_heading = ARCHIVE_SECTION_TITLES[1] if zh else ARCHIVE_SECTION_TITLES[0]
            v.append(f"weakness-archive: missing section '## {archive_heading}'. Fix: add standard section.")
        else:
            _validate_closed(archive_body, "weakness-archive")

    if seen_ids:
        missing_ids = sorted(set(range(1, max(seen_ids) + 1)) - seen_ids)
        if missing_ids:
            v.append(
                f"weakness-ledger: non-sequential IDs; missing {missing_ids}. "
                f"Fix: never delete IDs—move closed/merged items to Closed or Merged / weakness-archive.md."
            )

    valid_merge_dest = active_ids | graduated_ids
    for src, dst in merge_targets:
        if src == dst:
            v.append(f"weakness-ledger: #{src} cannot merge into itself. Fix: point to parent ID.")
        elif dst not in valid_merge_dest:
            v.append(f"weakness-ledger: #{src} merges into #{dst}, which is neither active nor graduated. Fix: target valid parent ID.")

    # Relative link and anchor checks
    for check_text, label in ((text, "weakness-ledger"), (archive_text, "weakness-archive")):
        if not check_text:
            continue
        for target in LINK_RE.findall(check_text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if target.startswith("#"):
                frag = urllib.parse.unquote(target[1:])
                if frag and not _has_anchor(check_text, frag):
                    v.append(f"{label}: broken in-page anchor '{target}'. Fix: add matching <a id=\"{frag}\"></a> or heading.")
                continue
            rel_part, frag_part = target.split("#", 1) if "#" in target else (target, "")
            rel = urllib.parse.unquote(rel_part)
            frag = urllib.parse.unquote(frag_part)
            if not rel:
                continue
            target_path = root / rel
            if not target_path.exists():
                v.append(f"{label}: broken local link '{target}'. Fix: create missing file or fix relative path.")
                continue
            if frag and target_path.suffix.lower() in (".md", ".html"):
                target_text = target_path.read_text(encoding="utf-8", errors="ignore")
                if not _has_anchor(target_text, frag):
                    v.append(f"{label}: missing target anchor '{target}'. Fix: add id=\"{frag}\" or matching heading.")

    return v


def run_checks(root: Path, subjects_filter: list[str] | None = None, as_of: date | None = None, skip_weakness: bool = False) -> tuple[int, list[str]]:
    as_of_date = as_of or date.today()
    config, cfg_errors = load_config(root)
    if cfg_errors or config is None:
        return 1, cfg_errors

    limits = config.get("limits", {})
    all_subjects = config.get("subjects", [])
    if subjects_filter:
        selected = [s for s in all_subjects if s["slug"] in subjects_filter or s["name"] in subjects_filter]
        unknown = [x for x in subjects_filter if x not in {s["slug"] for s in all_subjects} | {s["name"] for s in all_subjects}]
        if unknown:
            return 1, [f"config: unknown subject(s) {unknown}. Fix: use slugs defined in study.config.json."]
    else:
        selected = all_subjects

    messages: list[str] = []
    bad = 0
    language = str(config.get("language", "en"))
    for sub in selected:
        vs = check_subject(root, sub, limits, as_of_date, language=language)
        p = root / sub["slug"] / "profile.md"
        chars = len(p.read_text(encoding="utf-8")) if p.exists() else 0
        cap = sub.get("profile_max_chars", 12000)
        status = "OK " if not vs else "BAD"
        messages.append(f"{status} {sub['slug']:<18} {chars:>6} chars / cap {cap}")
        for x in vs:
            messages.append(f"   - {x}")
        bad += len(vs)

    if not skip_weakness:
        vs = check_weakness_ledger(root, config, as_of_date)
        wp = root / "weakness-ledger.md"
        chars = len(wp.read_text(encoding="utf-8")) if wp.exists() else 0
        cap = limits.get("weakness_max_chars", 15000)
        status = "OK " if not vs else "BAD"
        messages.append(f"{status} {'weakness-ledger':<18} {chars:>6} chars / cap {cap}")
        for x in vs:
            messages.append(f"   - {x}")
        bad += len(vs)

    if not skip_weakness and config.get("planning"):
        from lesson_plan import make_plan
        try:
            plan = make_plan(root, as_of_date, offline=True)
            for row in plan["today"] + plan["pending"] + plan["blocked"]:
                if row["focus"] and row["due"] < as_of_date:
                    messages.append(f"WARN overdue focus #{row['wid']} from {row['due']} retained in plan")
            messages.append(f"OK  review coverage     {plan['coverage']['accounted']} tasks")
        except (ValueError, OSError, OverflowError) as exc:
            messages.append(f"BAD review coverage: {exc}")
            bad += 1
    return (1 if bad else 0), messages


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate a StudyStack learner vault against study.config.json.")
    ap.add_argument("subjects", nargs="*", help="Optional subject slugs to validate (default: all).")
    ap.add_argument("--root", default=".", help="Path to learner vault root (default: current directory).")
    ap.add_argument("--as-of", default=None, help="Reference date YYYY-MM-DD (default: today).")
    ap.add_argument("--skip-weakness", action="store_true", help="Skip weakness-ledger.md validation.")
    args = ap.parse_args(argv)
    as_of = datetime.strptime(args.as_of, "%Y-%m-%d").date() if args.as_of else date.today()
    code, msgs = run_checks(Path(args.root).resolve(), args.subjects or None, as_of, args.skip_weakness)
    for line in msgs:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""init_vault.py — Scaffold a clean, lint-verified StudyStack learner vault.

Supports both 'self' (independent learner) and 'companion' (parent/tutor + student) modes.
Never overwrites existing vault files unless --force is passed.

Pure Python standard library.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_vault  # noqa: E402
from _paths import resolve_templates_dir  # noqa: E402

DEFAULT_TEMPLATE_CONFIG = resolve_templates_dir(__file__) / "study.config.json"


def _format_header_block(cols: tuple[str, ...]) -> list[str]:
    return [
        "| " + " | ".join(cols) + " |",
        "|" + "|".join(["---"] * len(cols)) + "|",
    ]


def _write_if_needed(path: Path, content: str, force: bool) -> bool:
    if path.exists() and not force:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


_LEDGER_COPY = {
    "en": {
        "title": "# Weakness Ledger",
        "intro": "> Single source of truth for active bottlenecks (WIP cap: <= {focus_max} total, <= {focus_sub} per subject). Raw grading steps belong in `<subject>/log.md`.",
        "rubric_heading": "## Rubric (0-5)",
        "rubric_rows": [
            "| Level | Evidence Standard |",
            "|---|---|",
            "| `unlocated` | Blank or process-less miss; ask 1-2 neutral diagnostic cues on a clean figure |",
            "| `0/5` | Core concept or symbol not recognized |",
            "| `1/5` | First unhinted attempt fails or only fixed verbatim after seeing example |",
            "| `2/5` | Completed with guidance/hints or same-day right after lesson |",
            "| `3/5` | 1 verified unhinted pass (fresh variant, 90s flash drill, or FIRe) |",
            "| `4/5` | Graduated: >=2 unhinted passes on distinct dates (>=1 full task/FIRe); move below |",
            "| `5/5` | Retained cleanly on delayed spiral check >=14 days after 4/5 |",
        ],
        "focus_suffix": " (Cap {focus_max}, <= {focus_sub} per subject)",
        "archive_title": "# Weakness Archive",
        "archive_intro": "> Historical graduated and merged items rolled over from `weakness-ledger.md`.",
    },
    "zh": {
        "title": "# 弱项清单",
        "intro": "> 活跃弱项唯一真源（主攻池上限：全科 ≤ {focus_max} 项，单科 ≤ {focus_sub} 项）。逐题批改与作答过程记录在 `<科目>/log.md`。",
        "rubric_heading": "## 定级与销号规则",
        "rubric_rows": [
            "| 状态 | 含义与判定依据 |",
            "|---|---|",
            "| `待定位` | 纯空白、无过程选填或字迹不清；下次先对干净原图做 1–2 句无提示诊断 |",
            "| `0/5` | 确认连核心概念、图形符号或对象指代都不认识 |",
            "| `1/5` | 认得概念，但无提示首答仍错，或仅照例题原样订正改对 |",
            "| `2/5` | 在提示或示范下完成，或听讲当天刚改对（或提示条件未报） |",
            "| `3/5` | 隔天无提示新题、合规 90 秒闪测或高阶连带独立过 1 次，差 1 次完整题终审 |",
            "| `4/5` | 已销号：跨 2 日无提示过 ≥2 次（至少 1 次完整题/连带）；立即移入下方已销号表 |",
            "| `5/5` | 达 4/5 后跨 14 天以上螺旋回抽仍稳固，能讲清理由与边界反例 |",
        ],
        "focus_suffix": "（上限 {focus_max} 项，单科 ≤ {focus_sub} 项）",
        "archive_title": "# 弱项销号归档",
        "archive_intro": "> 承接 `weakness-ledger.md` 中滚动归档的历史已销号与已并号条目。",
    },
}


def build_weakness_ledger(config: dict) -> str:
    limits = config.get("limits", {})
    focus_max = limits.get("focus_pool_max", 5)
    focus_sub = limits.get("focus_per_subject_max", 2)
    zh = check_vault.is_zh_language(config.get("language"))
    lang_idx = 1 if zh else 0
    copy = _LEDGER_COPY["zh" if zh else "en"]
    headers = check_vault.preferred_headers(config.get("language"))
    focus_hdr = _format_header_block(headers["focus"])
    subject_hdr = _format_header_block(headers["subject"])
    closed_hdr = _format_header_block(headers["closed"])

    focus_title = check_vault.FOCUS_SECTION_TITLES[lang_idx] + copy["focus_suffix"].format(
        focus_max=focus_max, focus_sub=focus_sub
    )
    closed_title = check_vault.CLOSED_SECTION_TITLES[lang_idx]

    lines = [
        copy["title"],
        "",
        copy["intro"].format(focus_max=focus_max, focus_sub=focus_sub),
        "",
        copy["rubric_heading"],
        "",
        *copy["rubric_rows"],
        "",
        f"## {focus_title}",
        "",
        *focus_hdr,
        "",
    ]
    for sub in config.get("subjects", []):
        lines.extend([
            f"## {sub['name']}",
            "",
            *subject_hdr,
            "",
        ])
    lines.extend([
        f"## {closed_title}",
        "",
        *closed_hdr,
        "",
    ])
    return "\n".join(lines)


def build_weakness_archive(config: dict | None = None) -> str:
    lang = (config or {}).get("language")
    zh = check_vault.is_zh_language(lang)
    copy = _LEDGER_COPY["zh" if zh else "en"]
    archive_title = check_vault.ARCHIVE_SECTION_TITLES[1 if zh else 0]
    closed_hdr = _format_header_block(check_vault.preferred_headers(lang)["closed"])
    return "\n".join([
        copy["archive_title"],
        "",
        copy["archive_intro"],
        "",
        f"## {archive_title}",
        "",
        *closed_hdr,
        "",
    ])


def build_subject_profile(sub: dict, config: dict, today_str: str) -> str:
    zh = check_vault.is_zh_language(config.get("language"))
    if zh:
        mode_note = (
            "伴学模式：给学生看的材料不带内部编号与标签，批改原图逐题核实。"
            if config.get("mode") == "companion"
            else "自学模式：先独立无提示作答，再展开折叠答案核对。"
        )
        return "\n".join([
            f"# {sub['name']} — 学科说明",
            "",
            "## 目标",
            f"- 在{sub['name']}建立隔天无提示可迁移的真实掌握。",
            f"- {mode_note}",
            "",
            "## 优势",
            "- 初始基线待首次 3 分钟看图选路微探针后补充。",
            "",
            "## 近期快照",
            f"- {today_str}: 已初始化{sub['name']}学习库，准备进行首次微探针（日志 {today_str}）。",
            "",
            "## 当前待办",
            "- 制作新材料前先检查 `ledger.md` 与 `../weakness-ledger.md`。",
            "- 开新章节前先做 3 分钟看图选路微探针，再决定是否精讲。",
            "",
        ])
    mode_note = (
        "Companion mode: keep student-facing materials free of internal IDs and inspect raw work carefully."
        if config.get("mode") == "companion"
        else "Self-learner mode: commit to unhinted attempts before opening collapsible solutions."
    )
    return "\n".join([
        f"# {sub['name']} — Subject Profile",
        "",
        "## Goals",
        f"- Build unhinted, delayed-transfer mastery in {sub['name']}.",
        f"- {mode_note}",
        "",
        "## Strengths",
        "- Initial baseline pending first 3-minute micro-probe.",
        "",
        "## Recent Snapshots",
        f"- {today_str}: Vault initialized for {sub['name']}; ready for first micro-probe (log {today_str}).",
        "",
        "## Active Todo",
        "- Check `ledger.md` and `../weakness-ledger.md` before authoring new materials.",
        "- Run a 3-minute visual route-selection micro-probe before lecturing the next chapter.",
        "",
    ])


def build_subject_ledger(sub: dict, config: dict | None = None) -> str:
    if check_vault.is_zh_language((config or {}).get("language")):
        return "\n".join([
            f"# {sub['name']} — 学科台账",
            "",
            "> 记录当前章节进度、微探针先验通过项与待排复测队列。",
            "",
            "## 当前队列",
            "- *（空 — 启动 StudyStack（如 `/study-mode` 或在 WorkBuddy 中调用 `study-stack` 技能）开启新章节或批改作答后自动写入。）*",
            "",
        ])
    return "\n".join([
        f"# {sub['name']} — Active Ledger",
        "",
        "> Working notes for current topics, prior-route probe passes, and upcoming verification plans.",
        "",
        "## Current Queue",
        "- *(Empty — start StudyStack (e.g., `/study-mode` or the `study-stack` skill in WorkBuddy) on a new topic or completed problem set to populate.)*",
        "",
    ])


def build_subject_log(sub: dict, today_str: str, config: dict | None = None) -> str:
    if check_vault.is_zh_language((config or {}).get("language")):
        return "\n".join([
            "> 只追加的原始学习证据日志。新条目写在最上面（`- YYYY-MM-DD: ...`），绝不改写历史记录。",
            "",
            f"- {today_str}: 初始化 `{sub['slug']}` 学科目录。",
            "",
        ])
    return "\n".join([
        "> Append-only raw learning evidence log. Prepend new entries at the top (`- YYYY-MM-DD: ...`); never rewrite historical lines.",
        "",
        f"- {today_str}: Initialized `{sub['slug']}` workspace.",
        "",
    ])


def init_vault(root: Path, config: dict, force: bool = False, today: date | None = None) -> list[Path]:
    today_str = (today or date.today()).isoformat()
    created: list[Path] = []
    root.mkdir(parents=True, exist_ok=True)

    cfg_path = root / "study.config.json"
    if _write_if_needed(cfg_path, json.dumps(config, indent=2, ensure_ascii=False) + "\n", force):
        created.append(cfg_path)
    if _write_if_needed(root / "weakness-ledger.md", build_weakness_ledger(config), force):
        created.append(root / "weakness-ledger.md")
    if _write_if_needed(root / "weakness-archive.md", build_weakness_archive(config), force):
        created.append(root / "weakness-archive.md")

    for sub in config.get("subjects", []):
        sub_dir = root / sub["slug"]
        (sub_dir / "lessons").mkdir(parents=True, exist_ok=True)
        if _write_if_needed(sub_dir / "profile.md", build_subject_profile(sub, config, today_str), force):
            created.append(sub_dir / "profile.md")
        if _write_if_needed(sub_dir / "ledger.md", build_subject_ledger(sub, config), force):
            created.append(sub_dir / "ledger.md")
        if _write_if_needed(sub_dir / "log.md", build_subject_log(sub, today_str, config), force):
            created.append(sub_dir / "log.md")

    return created


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Scaffold a clean StudyStack learner vault.")
    ap.add_argument("--root", default=".", help="Target directory for the learner vault.")
    ap.add_argument("--config", default=None, help="Existing study.config.json path (otherwise uses template).")
    ap.add_argument("--mode", choices=("self", "companion"), default=None, help="Override mode when generating from template.")
    ap.add_argument("--language", "--lang", dest="language", default=None, help="Vault language, e.g. en or zh-CN.")
    ap.add_argument("--subjects", default=None, help="Comma-separated slug:Name pairs, e.g. maths:Mathematics,physics:Physics.")
    ap.add_argument("--rest-weekdays", default=None, help="Comma-separated weekday ints 0=Mon..6=Sun, e.g. 4 for Friday.")
    ap.add_argument("--force", action="store_true", help="Overwrite existing files.")
    args = ap.parse_args(argv)

    cfg_src = Path(args.config) if args.config else DEFAULT_TEMPLATE_CONFIG
    config = json.loads(cfg_src.read_text(encoding="utf-8"))

    if args.mode:
        config["mode"] = args.mode
    if args.language:
        config["language"] = args.language
    if args.subjects:
        subs = []
        for entry in args.subjects.split(","):
            entry = entry.strip()
            if not entry:
                continue
            if ":" in entry:
                slug, name = entry.split(":", 1)
            else:
                slug, name = entry.lower().replace(" ", "-"), entry
            subs.append({"slug": slug.strip(), "name": name.strip(), "profile_max_chars": 12000})
        if subs:
            config["subjects"] = subs
    if args.rest_weekdays is not None:
        days = [int(x.strip()) for x in args.rest_weekdays.split(",") if x.strip()]
        config.setdefault("rhythm", {})["rest_weekdays"] = days

    created = init_vault(Path(args.root).resolve(), config, force=args.force)
    print(f"OK  initialized vault at {Path(args.root).resolve()} ({len(created)} files written)")
    for p in created:
        print(f"   + {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

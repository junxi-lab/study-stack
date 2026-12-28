#!/usr/bin/env python3
"""build_board.py — Generate a zero-dependency offline visual dashboard (board.html)
directly from a StudyStack learner vault's single-source files:
  - study.config.json
  - weakness-ledger.md (+ optional weakness-archive.md)
  - <subject>/log.md

Single source of truth: never writes back to vault data files. Pure Python standard library.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import html
import json
from pathlib import Path
import re
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_vault  # noqa: E402

WEEKDAY_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
WEEKDAY_ZH = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
WEEKDAY_ZH_CHAR = ("一", "二", "三", "四", "五", "六", "日")
EMPTY_ANCHOR = r"""<a\s+id\s*=\s*(?:"[^"]+"|'[^']+')\s*>\s*</a>"""
LOG_ENTRY_RE = re.compile(
    r"^-\s+(?:" + EMPTY_ANCHOR + r"\s*)*\**(\d{4}-\d{2}-\d{2})\**[:：]?\s*(.+)$"
)
PALETTE = ("#174EA6", "#B92D28", "#176B45", "#8A5900", "#6B3FA0", "#0E7490")

_BOARD_UI = {
    "en": {
        "html_lang": "en",
        "weekdays": WEEKDAY_SHORT,
        "day_chars": tuple(w[0] for w in WEEKDAY_SHORT),
        "rest_sep": ", ",
        "rest_none": "None",
        "day_title": "{day} · {cnt} logged event(s)",
        "empty_focus": "No active focus slots right now — run a micro-probe or review recent work.",
        "due_overdue": "Overdue {days}d",
        "due_today": "In 0d",
        "due_in": "In {days}d",
        "no_log": "No log yet",
        "zero_bottlenecks": "0 active bottlenecks",
        "clean_slate": "Clean slate — ready for next micro-probe.",
        "last_log": "Last log: ",
        "no_events": "No logged sessions yet.",
        "no_closed": "No graduated or merged items yet.",
        "mode_companion": "Companion Mode",
        "mode_self": "Self-Learner Mode",
        "default_learner": "Learner",
        "title": "StudyStack Board · {name}",
        "eyebrow": "StudyStack · {mode} · As of {as_of}",
        "theme_btn": "Toggle Light / Dark",
        "kpi_aria": "Vault overview",
        "kpi_focus_t": "Focus Pool (WIP)",
        "kpi_focus_s": "Hard cap active",
        "kpi_active_t": "Active Bottlenecks",
        "kpi_active_s": "Across {n} subject(s)",
        "kpi_grad_t": "Graduated (4/5+)",
        "kpi_grad_s": "Verified unhinted",
        "kpi_health_t": "Ledger Health",
        "kpi_health_s": "{chars:,} / {cap:,} chars",
        "kpi_rhythm_t": "Human Rhythm",
        "kpi_rhythm_num": "{mins}m",
        "kpi_rhythm_s": "Stop {stop} · Rest: {rest}",
        "h2_focus": "Active Focus Pool",
        "h2_subjects": "Subjects",
        "h2_feed": "Last 14 Days &amp; Evidence Feed",
        "strip_aria": "14 day activity",
        "h2_closed": "Graduated &amp; Merged History",
        "th": ("ID", "Skill", "Level", "Closure"),
        "footer": "Generated strictly from single-source vault files by StudyStack build_board.py · Offline single-file HTML.",
    },
    "zh": {
        "html_lang": "zh-CN",
        "weekdays": WEEKDAY_ZH,
        "day_chars": WEEKDAY_ZH_CHAR,
        "rest_sep": "、",
        "rest_none": "无",
        "day_title": "{day} · {cnt} 条记录",
        "empty_focus": "当前没有排入主攻池的弱项 — 可以先跑一次 3 分钟微探针或核对最近作答。",
        "due_overdue": "逾期 {days} 天",
        "due_today": "今天到期",
        "due_in": "剩 {days} 天",
        "no_log": "暂无日志",
        "zero_bottlenecks": "0 项活跃弱项",
        "clean_slate": "当前清空 — 可安排下一次微探针。",
        "last_log": "最近日志：",
        "no_events": "暂无学习日志记录。",
        "no_closed": "暂无已销号或已并号记录。",
        "mode_companion": "伴学模式",
        "mode_self": "自学模式",
        "default_learner": "学习者",
        "title": "StudyStack 看板 · {name}",
        "eyebrow": "StudyStack · {mode} · 截至 {as_of}",
        "theme_btn": "切换浅色 / 深色",
        "kpi_aria": "学习库总览",
        "kpi_focus_t": "当前主攻池 (WIP)",
        "kpi_focus_s": "上限生效中",
        "kpi_active_t": "活跃弱项",
        "kpi_active_s": "覆盖 {n} 个学科",
        "kpi_grad_t": "已销号 (4/5+)",
        "kpi_grad_s": "无提示实证通过",
        "kpi_health_t": "清单健康度",
        "kpi_health_s": "{chars:,} / {cap:,} 字",
        "kpi_rhythm_t": "学习节奏",
        "kpi_rhythm_num": "{mins}分钟",
        "kpi_rhythm_s": "最迟 {stop} · 休息：{rest}",
        "h2_focus": "当前主攻池",
        "h2_subjects": "各科状态",
        "h2_feed": "近 14 天动态与证据流",
        "strip_aria": "近 14 天活跃度",
        "h2_closed": "已销号与并号记录",
        "th": ("编号", "动作", "等级", "销号 / 并号"),
        "footer": "由 StudyStack build_board.py 从单真源学习库文件直接生成 · 离线单文件 HTML。",
    },
}


@dataclass(frozen=True)
class FocusCard:
    slot: str
    subject: str
    wid: int
    title: str
    level: str
    next_action: str
    target_date: str
    days_left: int | None


@dataclass(frozen=True)
class ActiveItem:
    wid: int
    subject: str
    title: str
    level: str
    next_check: str


@dataclass(frozen=True)
class ClosedItem:
    wid: int
    title: str
    level: str
    closure: str
    slug: str | None = None


@dataclass(frozen=True)
class LogEvent:
    day: date
    subject: str
    summary: str


def _strip_md(text: str) -> str:
    text = re.sub(EMPTY_ANCHOR, "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.replace("**", "").replace("`", "").strip()


def parse_vault_data(root: Path, as_of: date) -> dict:
    config, errors = check_vault.load_config(root)
    if errors or config is None:
        raise ValueError("; ".join(errors))

    ledger_path = root / "weakness-ledger.md"
    ledger_text = ledger_path.read_text(encoding="utf-8") if ledger_path.exists() else ""
    secs = check_vault.parse_sections(ledger_text)

    # Parse Active Focus Pool (EN / ZH)
    focus_cards: list[FocusCard] = []
    focus_body = check_vault.find_exact_section_any(secs, check_vault.FOCUS_SECTION_TITLES)
    for row in check_vault.parse_canonical_table(
        focus_body, check_vault.VALID_FOCUS_TABLE_HEADERS, check_vault.FOCUS_CANONICAL_KEYS
    ):
        skill_cell = row.get("skill", "")
        m = re.search(r"\[#(\d+)\s+([^\]]+)\]", skill_cell)
        wid = int(m.group(1)) if m else 0
        title = m.group(2).strip() if m else _strip_md(skill_cell)
        due_str = row.get("target_date", "").strip("* `")
        days_left = None
        try:
            days_left = (datetime.strptime(due_str, "%Y-%m-%d").date() - as_of).days
        except ValueError:
            pass
        focus_cards.append(FocusCard(
            slot=row.get("slot", ""),
            subject=row.get("subject", ""),
            wid=wid,
            title=title,
            level=row.get("level", "").strip("* `"),
            next_action=_strip_md(row.get("next_action", "")),
            target_date=due_str,
            days_left=days_left,
        ))

    # Parse Active Subject Tables
    active_items: list[ActiveItem] = []
    for sub in config.get("subjects", []):
        body = check_vault.find_exact_section(secs, sub["name"])
        for row in check_vault.parse_canonical_table(
            body, check_vault.VALID_SUBJECT_TABLE_HEADERS, check_vault.SUBJECT_CANONICAL_KEYS
        ):
            id_str = row.get("id", "")
            if not id_str.isdecimal():
                continue
            active_items.append(ActiveItem(
                wid=int(id_str),
                subject=sub["name"],
                title=_strip_md(row.get("skill", "")),
                level=row.get("level", "").strip("* `"),
                next_check=_strip_md(row.get("next_check", "")),
            ))

    # Parse Closed / Merged (+ Archive)
    closed_items: list[ClosedItem] = []
    archive_path = root / "weakness-archive.md"
    archive_body = (
        check_vault.find_exact_section_any(
            check_vault.parse_sections(archive_path.read_text(encoding="utf-8")),
            check_vault.ARCHIVE_SECTION_TITLES,
        )
        if archive_path.exists()
        else None
    )
    for body in (
        check_vault.find_exact_section_any(secs, check_vault.CLOSED_SECTION_TITLES),
        archive_body,
    ):
        for row in check_vault.parse_canonical_table(
            body, check_vault.VALID_CLOSED_TABLE_HEADERS, check_vault.CLOSED_CANONICAL_KEYS
        ):
            id_str = row.get("id", "")
            if not id_str.isdecimal():
                continue
            linked = {sub["slug"] for sub in config["subjects"]
                      if f']({sub["slug"]}/' in row.get("evidence", "")}
            closed_items.append(ClosedItem(
                wid=int(id_str),
                title=_strip_md(row.get("skill", "")),
                level=row.get("level", "").strip("* `"),
                closure=row.get("closure", "").strip("* `"),
                slug=next(iter(linked)) if len(linked) == 1 else None,
            ))

    # Parse Subject Logs
    events: list[LogEvent] = []
    subject_last_active: dict[str, date | None] = {}
    for sub in config.get("subjects", []):
        log_path = root / sub["slug"] / "log.md"
        latest: date | None = None
        if log_path.exists():
            for line in log_path.read_text(encoding="utf-8").splitlines():
                m = LOG_ENTRY_RE.match(line.strip())
                if not m or re.match(r"@lesson\b", m[2]):
                    continue
                try:
                    d = datetime.strptime(m.group(1), "%Y-%m-%d").date()
                except ValueError:
                    continue
                if latest is None or d > latest:
                    latest = d
                events.append(LogEvent(day=d, subject=sub["name"], summary=_strip_md(m.group(2))))
        subject_last_active[sub["name"]] = latest

    events.sort(key=lambda e: e.day, reverse=True)
    return {
        "config": config,
        "as_of": as_of,
        "ledger_chars": len(ledger_text),
        "focus_cards": focus_cards,
        "active_items": active_items,
        "closed_items": closed_items,
        "events": events,
        "subject_last_active": subject_last_active,
    }


def render_board_html(data: dict, agenda: str = "") -> str:
    cfg = data["config"]
    as_of: date = data["as_of"]
    limits = cfg.get("limits", {})
    rhythm = cfg.get("rhythm", {})
    learner = cfg.get("learner", {})
    subjects = cfg.get("subjects", [])

    focus_cards: list[FocusCard] = data["focus_cards"]
    active_items: list[ActiveItem] = data["active_items"]
    closed_items: list[ClosedItem] = data["closed_items"]
    events: list[LogEvent] = data["events"]
    last_active: dict[str, date | None] = data["subject_last_active"]

    ui = _BOARD_UI["zh" if check_vault.is_zh_language(cfg.get("language")) else "en"]
    focus_cap = int(limits.get("focus_pool_max", 5))
    weakness_cap = int(limits.get("weakness_max_chars", 15000))
    ledger_pct = min(100, round((data["ledger_chars"] / max(1, weakness_cap)) * 100))
    graduated_count = sum(
        1 for c in closed_items if c.level in ("4/5", "5/5") and not check_vault.MERGE_RE.fullmatch(c.closure)
    )
    rest_labels = (
        ui["rest_sep"].join(ui["weekdays"][d] for d in rhythm.get("rest_weekdays", []) if 0 <= d <= 6)
        or ui["rest_none"]
    )

    # 14-day activity strip
    day_counts = Counter(e.day for e in events)
    strip_cells = []
    for delta in range(13, -1, -1):
        d = as_of - timedelta(days=delta)
        cnt = day_counts.get(d, 0)
        tone = "lvl-0" if cnt == 0 else ("lvl-1" if cnt == 1 else "lvl-2")
        rest_cls = " rest" if d.weekday() in rhythm.get("rest_weekdays", []) else ""
        day_lbl = ui["day_chars"][d.weekday()]
        day_title = ui["day_title"].format(day=d.isoformat(), cnt=cnt)
        strip_cells.append(
            f'<div class="day-cell {tone}{rest_cls}" title="{day_title}">'
            f'<span>{d.strftime("%d")}</span><small>{day_lbl}</small></div>'
        )

    # Focus pool cards HTML
    focus_html_parts = []
    if not focus_cards:
        focus_html_parts.append(f'<p class="empty">{ui["empty_focus"]}</p>')
    for fc in focus_cards:
        if fc.days_left is None:
            due_chip = f'<span class="chip">{html.escape(fc.target_date)}</span>'
        elif fc.days_left < 0:
            due_text = ui["due_overdue"].format(days=abs(fc.days_left))
            due_chip = f'<span class="chip err">{due_text} · {html.escape(fc.target_date)}</span>'
        elif fc.days_left <= 2:
            due_text = ui["due_today"] if fc.days_left == 0 else ui["due_in"].format(days=fc.days_left)
            due_chip = f'<span class="chip warn">{due_text} · {html.escape(fc.target_date)}</span>'
        else:
            due_text = ui["due_in"].format(days=fc.days_left)
            due_chip = f'<span class="chip ok">{due_text} · {html.escape(fc.target_date)}</span>'
        focus_html_parts.append(
            f'<article class="focus-card">'
            f'<div class="fc-top"><span class="slot">{html.escape(fc.slot)} · {html.escape(fc.subject)}</span>'
            f'<span class="lvl-pill">{html.escape(fc.level)}</span></div>'
            f'<h3>#{fc.wid} {html.escape(fc.title)}</h3>'
            f'<p class="fc-next">{html.escape(fc.next_action)}</p>'
            f'<div class="fc-foot">{due_chip}</div>'
            f'</article>'
        )

    # Subject cards HTML
    subject_cards_html = []
    for idx, sub in enumerate(subjects):
        name = sub["name"]
        accent = PALETTE[idx % len(PALETTE)]
        items = [it for it in active_items if it.subject == name]
        lvl_counts = Counter(it.level for it in items)
        la = last_active.get(name)
        la_text = la.isoformat() if la else ui["no_log"]
        stale = la is not None and (as_of - la).days > 14
        pills = "".join(
            f'<span class="mini-pill">{html.escape(lv)}: <b>{lvl_counts[lv]}</b></span>'
            for lv in ("unlocated", "待定位", "0/5", "1/5", "2/5", "3/5")
            if lvl_counts[lv] > 0
        ) or f'<span class="mini-pill ok">{ui["zero_bottlenecks"]}</span>'
        item_list = "".join(
            f'<li><code>#{it.wid}</code> <span class="lv-tag">{html.escape(it.level)}</span> {html.escape(it.title)}</li>'
            for it in items[:5]
        ) or f'<li class="muted">{ui["clean_slate"]}</li>'
        subject_cards_html.append(
            f'<article class="sub-card" style="--accent:{accent}">'
            f'<div class="sub-head"><h3>{html.escape(name)}</h3>'
            f'<span class="chip {"warn" if stale else ""}">{ui["last_log"]}{html.escape(la_text)}</span></div>'
            f'<div class="pill-row">{pills}</div>'
            f'<ul class="sub-list">{item_list}</ul>'
            f'</article>'
        )

    # Recent log rows
    recent_rows = "".join(
        f'<li><span class="ev-date">{ev.day.isoformat()}</span>'
        f'<span class="ev-sub">{html.escape(ev.subject)}</span>'
        f'<span class="ev-txt">{html.escape(ev.summary)}</span></li>'
        for ev in events[:10]
    ) or f'<li class="muted">{ui["no_events"]}</li>'

    # Closed rows
    closed_rows = "".join(
        f'<tr><td>#{c.wid}</td><td>{html.escape(c.title)}</td><td><code>{html.escape(c.level)}</code></td><td>{html.escape(c.closure)}</td></tr>'
        for c in closed_items[:12]
    ) or f'<tr><td colspan="4" class="muted">{ui["no_closed"]}</td></tr>'

    mode_label = ui["mode_companion"] if cfg.get("mode") == "companion" else ui["mode_self"]
    learner_name = html.escape(str(learner.get("name", ui["default_learner"])))
    learner_goal = html.escape(str(learner.get("goal", "")))
    html_lang = ui["html_lang"]
    title_text = ui["title"].format(name=learner_name)
    eyebrow_text = ui["eyebrow"].format(mode=mode_label, as_of=as_of.isoformat())
    theme_btn_text = ui["theme_btn"]
    kpi_aria = ui["kpi_aria"]
    kpi_focus_t, kpi_focus_s = ui["kpi_focus_t"], ui["kpi_focus_s"]
    kpi_active_t, kpi_active_s = ui["kpi_active_t"], ui["kpi_active_s"].format(n=len(subjects))
    kpi_grad_t, kpi_grad_s = ui["kpi_grad_t"], ui["kpi_grad_s"]
    kpi_health_t = ui["kpi_health_t"]
    kpi_health_s = ui["kpi_health_s"].format(chars=data["ledger_chars"], cap=weakness_cap)
    kpi_rhythm_t = ui["kpi_rhythm_t"]
    kpi_rhythm_num = ui["kpi_rhythm_num"].format(mins=rhythm.get("daily_budget_minutes", 75))
    kpi_rhythm_s = ui["kpi_rhythm_s"].format(
        stop=html.escape(str(rhythm.get("stop_time", "22:00"))), rest=rest_labels
    )
    h2_focus, h2_subjects, h2_feed = ui["h2_focus"], ui["h2_subjects"], ui["h2_feed"]
    strip_aria, h2_closed = ui["strip_aria"], ui["h2_closed"]
    th_id, th_skill, th_level, th_closure = ui["th"]
    footer_text = ui["footer"]

    return f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <title>{title_text}</title>
  <style>
    :root {{
      color-scheme: light dark;
      --paper: #FFF8E9; --paper-2: #F6EDDB; --card: #FFFDF7;
      --ink: #17223B; --muted: #596174; --line: #D9CEB9;
      --grid: rgba(23, 34, 59, 0.05);
      --primary: #B92D28; --primary-soft: #FDE2D8;
      --blue: #174EA6; --blue-soft: #DFEAFF;
      --green: #176B45; --green-soft: #DFF2E7;
      --gold: #8A5900; --gold-soft: #FFF0B8;
      --font-sans: "Inter", "Avenir Next", -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif;
      --font-serif: "Iowan Old Style", Georgia, "Songti SC", serif;
    }}
    :root[data-theme="dark"] {{
      --paper: #121722; --paper-2: #1B2230; --card: #1C2432;
      --ink: #F2EEE5; --muted: #B8BFCC; --line: #3C4655;
      --grid: rgba(255, 255, 255, 0.04);
      --primary: #FF8A7E; --primary-soft: #492A2A;
      --blue: #8EB6FF; --blue-soft: #263958;
      --green: #76D5A5; --green-soft: #1D3D30;
      --gold: #F2C35E; --gold-soft: #3A3018;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; color: var(--ink); background-color: var(--paper);
      background-image: linear-gradient(var(--grid) 1px, transparent 1px), linear-gradient(90deg, var(--grid) 1px, transparent 1px);
      background-size: 28px 28px;
      font-family: var(--font-sans); line-height: 1.6;
    }}
    main {{ max-width: 1060px; margin: 0 auto; padding: 1.5rem 1.25rem 4rem; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }}
    .eyebrow {{ font-size: 0.78rem; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: var(--primary); }}
    h1 {{ font-family: var(--font-serif); font-size: clamp(1.7rem, 1.2rem + 1.8vw, 2.4rem); margin: 0.25rem 0; line-height: 1.15; }}
    .goal {{ margin: 0; color: var(--muted); font-size: 0.95rem; max-width: 48ch; }}
    .theme-btn {{
      min-height: 44px; padding: 0.4rem 1rem; border: 1px solid var(--line); border-radius: 999px;
      background: var(--card); color: var(--ink); font-weight: 700; cursor: pointer;
    }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 0.8rem; margin-bottom: 1.8rem; }}
    .kpi {{
      background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 1rem 1.1rem;
      box-shadow: 0 4px 0 var(--paper-2);
    }}
    .kpi b {{ display: block; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
    .kpi .num {{ font-family: var(--font-serif); font-size: 1.85rem; font-weight: 700; margin-top: 0.15rem; }}
    .kpi .sub {{ font-size: 0.82rem; color: var(--muted); }}
    h2 {{ font-family: var(--font-serif); font-size: 1.35rem; margin: 2rem 0 0.9rem; display: flex; align-items: center; gap: 0.5rem; }}
    .focus-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 0.85rem; }}
    .focus-card {{
      background: var(--card); border: 1.5px solid var(--ink); border-radius: 18px; padding: 1rem 1.15rem;
      box-shadow: 5px 5px 0 var(--ink); display: flex; flex-direction: column; gap: 0.45rem;
    }}
    .fc-top {{ display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; font-size: 0.8rem; font-weight: 700; color: var(--muted); }}
    .lvl-pill {{ background: var(--primary-soft); color: var(--primary); padding: 0.1rem 0.5rem; border-radius: 999px; font-weight: 800; }}
    .focus-card h3 {{ margin: 0; font-size: 1rem; line-height: 1.4; }}
    .fc-next {{ margin: 0; font-size: 0.88rem; color: var(--muted); flex: 1; }}
    .chip {{ display: inline-block; padding: 0.18rem 0.6rem; border-radius: 999px; font-size: 0.78rem; font-weight: 700; background: var(--paper-2); color: var(--ink); }}
    .chip.ok {{ background: var(--green-soft); color: var(--green); }}
    .chip.warn {{ background: var(--gold-soft); color: var(--gold); }}
    .chip.err {{ background: var(--primary-soft); color: var(--primary); }}
    .sub-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 0.85rem; }}
    .sub-card {{
      background: var(--card); border: 1px solid var(--line); border-top: 4px solid var(--accent);
      border-radius: 16px; padding: 1rem 1.15rem;
    }}
    .sub-head {{ display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; margin-bottom: 0.6rem; }}
    .sub-head h3 {{ margin: 0; font-family: var(--font-serif); font-size: 1.15rem; }}
    .pill-row {{ display: flex; flex-wrap: wrap; gap: 0.35rem; margin-bottom: 0.65rem; }}
    .mini-pill {{ font-size: 0.78rem; padding: 0.12rem 0.5rem; border-radius: 8px; background: var(--paper-2); }}
    .mini-pill.ok {{ background: var(--green-soft); color: var(--green); font-weight: 700; }}
    .sub-list {{ margin: 0; padding-left: 1.1rem; font-size: 0.88rem; }}
    .sub-list li {{ margin: 0.3rem 0; }}
    .lv-tag {{ font-size: 0.75rem; font-weight: 700; color: var(--blue); background: var(--blue-soft); padding: 0.05rem 0.35rem; border-radius: 5px; }}
    .panel {{ background: var(--card); border: 1px solid var(--line); border-radius: 18px; padding: 1.1rem 1.2rem; }}
    .strip {{ display: grid; grid-template-columns: repeat(14, minmax(0, 1fr)); gap: 0.35rem; margin-bottom: 1rem; }}
    .day-cell {{
      border: 1px solid var(--line); border-radius: 10px; padding: 0.35rem 0.2rem; text-align: center;
      font-size: 0.78rem; line-height: 1.2;
    }}
    .day-cell small {{ display: block; color: var(--muted); font-size: 0.68rem; }}
    .day-cell.lvl-0 {{ background: var(--paper); }}
    .day-cell.lvl-1 {{ background: var(--blue-soft); border-color: var(--blue); font-weight: 700; }}
    .day-cell.lvl-2 {{ background: var(--green-soft); border-color: var(--green); font-weight: 800; }}
    .day-cell.rest {{ border-style: dashed; }}
    .feed {{ list-style: none; padding: 0; margin: 0; display: grid; gap: 0.5rem; font-size: 0.88rem; }}
    .feed li {{ display: grid; grid-template-columns: 6.2rem 8.5rem 1fr; gap: 0.6rem; padding-bottom: 0.45rem; border-bottom: 1px dashed var(--line); }}
    .feed li:last-child {{ border-bottom: 0; padding-bottom: 0; }}
    .ev-date {{ font-variant-numeric: tabular-nums; font-weight: 700; color: var(--muted); }}
    .ev-sub {{ font-weight: 700; color: var(--blue); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    th, td {{ border-bottom: 1px solid var(--line); padding: 0.55rem 0.6rem; text-align: left; }}
    th {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.05em; }}
    .muted, .empty {{ color: var(--muted); }}
    footer {{ margin-top: 2.5rem; font-size: 0.8rem; color: var(--muted); border-top: 1px solid var(--line); padding-top: 1rem; }}
    @media (max-width: 680px) {{
      .strip {{ grid-template-columns: repeat(7, minmax(0, 1fr)); }}
      .feed li {{ grid-template-columns: 1fr; gap: 0.15rem; }}
    }}
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <div class="eyebrow">{eyebrow_text}</div>
      <h1>{learner_name}</h1>
      <p class="goal">{learner_goal}</p>
    </div>
    <button type="button" class="theme-btn" id="theme-toggle">{theme_btn_text}</button>
  </header>

  <section class="kpis" aria-label="{kpi_aria}">
    <div class="kpi"><b>{kpi_focus_t}</b><div class="num">{len(focus_cards)} / {focus_cap}</div><div class="sub">{kpi_focus_s}</div></div>
    <div class="kpi"><b>{kpi_active_t}</b><div class="num">{len(active_items)}</div><div class="sub">{kpi_active_s}</div></div>
    <div class="kpi"><b>{kpi_grad_t}</b><div class="num">{graduated_count}</div><div class="sub">{kpi_grad_s}</div></div>
    <div class="kpi"><b>{kpi_health_t}</b><div class="num">{ledger_pct}%</div><div class="sub">{kpi_health_s}</div></div>
    <div class="kpi"><b>{kpi_rhythm_t}</b><div class="num">{kpi_rhythm_num}</div><div class="sub">{kpi_rhythm_s}</div></div>
  </section>

  {agenda}
  <h2>{h2_focus}</h2>
  <section class="focus-grid">{''.join(focus_html_parts)}</section>

  <h2>{h2_subjects}</h2>
  <section class="sub-grid">{''.join(subject_cards_html)}</section>

  <h2>{h2_feed}</h2>
  <section class="panel">
    <div class="strip" aria-label="{strip_aria}">{''.join(strip_cells)}</div>
    <ul class="feed">{recent_rows}</ul>
  </section>

  <h2>{h2_closed}</h2>
  <section class="panel">
    <table>
      <thead><tr><th>{th_id}</th><th>{th_skill}</th><th>{th_level}</th><th>{th_closure}</th></tr></thead>
      <tbody>{closed_rows}</tbody>
    </table>
  </section>

  <footer>{footer_text}</footer>
</main>
<script>
(() => {{
  const root = document.documentElement;
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  const btn = document.getElementById('theme-toggle');
  const cur = () => root.dataset.theme || (media.matches ? 'dark' : 'light');
  btn.addEventListener('click', () => {{
    root.dataset.theme = cur() === 'dark' ? 'light' : 'dark';
  }});
}})();
</script>
</body>
</html>
"""


def board_bundle(root, data, *, offline=False, minutes=None):
    from lesson_plan import plan_from_data
    from plan_view import render_agenda, verify_board
    plan = plan_from_data(root, data, minutes=minutes, offline=offline)
    agenda = render_agenda(plan, data["config"])
    board = render_board_html(data, agenda)
    verify_board(plan, board)
    return {"plan": plan, "agenda": agenda, "board": board}


def build_board(root: Path, out_path: Path, as_of: date | None = None) -> Path:
    data = parse_vault_data(root, as_of or date.today())
    if data["config"].get("planning"):
        html_text = board_bundle(root, data, offline=True)["board"]
    else:
        html_text = render_board_html(data)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_text, encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build offline StudyStack visual dashboard (board.html).")
    ap.add_argument("--root", default=".", help="Path to StudyStack learner vault root.")
    ap.add_argument("--out", default=None, help="Output HTML path (default: <root>/board.html).")
    ap.add_argument("--as-of", default=None, help="Reference date YYYY-MM-DD (default: today).")
    ap.add_argument("--bundle", action="store_true", help="Print plan, agenda and board as JSON without writing")
    ap.add_argument("--finish", action="store_true", help="Validate the vault and close with zero remaining minutes by default")
    ap.add_argument("--offline", action="store_true", help="Skip optional card reads for --bundle or --finish")
    ap.add_argument("--minutes", type=int, help="Today's remaining minutes for --bundle or --finish")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    out_path = Path(args.out).resolve() if args.out else (root / "board.html")
    as_of = datetime.strptime(args.as_of, "%Y-%m-%d").date() if args.as_of else date.today()
    try:
        if args.finish:
            code, messages = check_vault.run_checks(root, as_of=as_of)
            if code:
                print("\n".join(messages), file=sys.stderr)
                return code
            if args.minutes is None:
                args.minutes = 0
        if args.bundle or args.finish:
            bundle = board_bundle(root, parse_vault_data(root, as_of), offline=args.offline, minutes=args.minutes)
            if args.bundle:
                print(json.dumps(bundle, default=date.isoformat, ensure_ascii=False))
            else:
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(bundle["board"], encoding="utf-8")
                print(json.dumps(bundle["plan"], default=date.isoformat, ensure_ascii=False, indent=2))
            return 0
        if args.minutes is not None:
            ap.error("--minutes requires --finish or --bundle")
        built = build_board(root, out_path, as_of=as_of)
    except Exception as exc:
        print(f"BAD {root}: {exc}", file=sys.stderr)
        return 1
    print(f"OK  built board {built} ({built.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

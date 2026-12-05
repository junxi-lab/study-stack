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
LOG_ENTRY_RE = re.compile(r"^- \**(\d{4}-\d{2}-\d{2})\**:?\s*(.+)$")
PALETTE = ("#174EA6", "#B92D28", "#176B45", "#8A5900", "#6B3FA0", "#0E7490")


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


@dataclass(frozen=True)
class LogEvent:
    day: date
    subject: str
    summary: str


def _strip_md(text: str) -> str:
    text = re.sub(r"<a id=\"[^\"]+\"></a>", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.replace("**", "").replace("`", "").strip()


def parse_vault_data(root: Path, as_of: date) -> dict:
    config, errors = check_vault.load_config(root)
    if errors or config is None:
        raise ValueError("; ".join(errors))

    ledger_path = root / "weakness-ledger.md"
    ledger_text = ledger_path.read_text(encoding="utf-8") if ledger_path.exists() else ""
    secs = check_vault.parse_sections(ledger_text)

    # Parse Active Focus Pool
    focus_cards: list[FocusCard] = []
    for row in check_vault.parse_table_dicts(check_vault.find_exact_section(secs, "Active Focus Pool")):
        skill_cell = row.get("Skill", "")
        m = re.search(r"\[#(\d+)\s+([^\]]+)\]", skill_cell)
        wid = int(m.group(1)) if m else 0
        title = m.group(2).strip() if m else _strip_md(skill_cell)
        due_str = row.get("Target Date", "").strip("* `")
        days_left = None
        try:
            days_left = (datetime.strptime(due_str, "%Y-%m-%d").date() - as_of).days
        except ValueError:
            pass
        focus_cards.append(FocusCard(
            slot=row.get("Slot", ""),
            subject=row.get("Subject", ""),
            wid=wid,
            title=title,
            level=row.get("Level", "").strip("* `"),
            next_action=_strip_md(row.get("Next Action & Channel", "")),
            target_date=due_str,
            days_left=days_left,
        ))

    # Parse Active Subject Tables
    active_items: list[ActiveItem] = []
    for sub in config.get("subjects", []):
        body = check_vault.find_exact_section(secs, sub["name"])
        for row in check_vault.parse_table_dicts(body):
            id_str = row.get("ID", "")
            if not id_str.isdecimal():
                continue
            active_items.append(ActiveItem(
                wid=int(id_str),
                subject=sub["name"],
                title=_strip_md(row.get("Target Skill", "")),
                level=row.get("Level", "").strip("* `"),
                next_check=_strip_md(row.get("Next Verification", "")),
            ))

    # Parse Closed / Merged (+ Archive)
    closed_items: list[ClosedItem] = []
    for body in (
        check_vault.find_exact_section(secs, "Closed or Merged"),
        (
            check_vault.find_exact_section(
                check_vault.parse_sections((root / "weakness-archive.md").read_text(encoding="utf-8")),
                "Archived Closed or Merged",
            )
            if (root / "weakness-archive.md").exists()
            else None
        ),
    ):
        for row in check_vault.parse_table_dicts(body):
            id_str = row.get("ID", "")
            if not id_str.isdecimal():
                continue
            closed_items.append(ClosedItem(
                wid=int(id_str),
                title=_strip_md(row.get("Target Skill", "")),
                level=row.get("Level at Close", "").strip("* `"),
                closure=row.get("Graduated Date or Merged Into", "").strip("* `"),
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
                if not m:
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


def render_board_html(data: dict) -> str:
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

    focus_cap = int(limits.get("focus_pool_max", 5))
    weakness_cap = int(limits.get("weakness_max_chars", 15000))
    ledger_pct = min(100, round((data["ledger_chars"] / max(1, weakness_cap)) * 100))
    graduated_count = sum(1 for c in closed_items if c.level in ("4/5", "5/5") and "merged" not in c.closure.lower())
    rest_labels = ", ".join(WEEKDAY_SHORT[d] for d in rhythm.get("rest_weekdays", []) if 0 <= d <= 6) or "None"

    # 14-day activity strip
    day_counts = Counter(e.day for e in events)
    strip_cells = []
    for delta in range(13, -1, -1):
        d = as_of - timedelta(days=delta)
        cnt = day_counts.get(d, 0)
        tone = "lvl-0" if cnt == 0 else ("lvl-1" if cnt == 1 else "lvl-2")
        rest_cls = " rest" if d.weekday() in rhythm.get("rest_weekdays", []) else ""
        strip_cells.append(
            f'<div class="day-cell {tone}{rest_cls}" title="{d.isoformat()} · {cnt} logged event(s)">'
            f'<span>{d.strftime("%d")}</span><small>{WEEKDAY_SHORT[d.weekday()][0]}</small></div>'
        )

    # Focus pool cards HTML
    focus_html_parts = []
    if not focus_cards:
        focus_html_parts.append('<p class="empty">No active focus slots right now — run a micro-probe or review recent work.</p>')
    for fc in focus_cards:
        if fc.days_left is None:
            due_chip = f'<span class="chip">{html.escape(fc.target_date)}</span>'
        elif fc.days_left < 0:
            due_chip = f'<span class="chip err">Overdue {abs(fc.days_left)}d · {html.escape(fc.target_date)}</span>'
        elif fc.days_left <= 2:
            due_chip = f'<span class="chip warn">In {fc.days_left}d · {html.escape(fc.target_date)}</span>'
        else:
            due_chip = f'<span class="chip ok">In {fc.days_left}d · {html.escape(fc.target_date)}</span>'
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
        la_text = la.isoformat() if la else "No log yet"
        stale = la is not None and (as_of - la).days > 14
        pills = "".join(
            f'<span class="mini-pill">{html.escape(lv)}: <b>{lvl_counts[lv]}</b></span>'
            for lv in ("unlocated", "0/5", "1/5", "2/5", "3/5")
            if lvl_counts[lv] > 0
        ) or '<span class="mini-pill ok">0 active bottlenecks</span>'
        item_list = "".join(
            f'<li><code>#{it.wid}</code> <span class="lv-tag">{html.escape(it.level)}</span> {html.escape(it.title)}</li>'
            for it in items[:5]
        ) or '<li class="muted">Clean slate — ready for next micro-probe.</li>'
        subject_cards_html.append(
            f'<article class="sub-card" style="--accent:{accent}">'
            f'<div class="sub-head"><h3>{html.escape(name)}</h3>'
            f'<span class="chip {"warn" if stale else ""}">Last log: {html.escape(la_text)}</span></div>'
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
    ) or '<li class="muted">No logged sessions yet.</li>'

    # Closed rows
    closed_rows = "".join(
        f'<tr><td>#{c.wid}</td><td>{html.escape(c.title)}</td><td><code>{html.escape(c.level)}</code></td><td>{html.escape(c.closure)}</td></tr>'
        for c in closed_items[:12]
    ) or '<tr><td colspan="4" class="muted">No graduated or merged items yet.</td></tr>'

    mode_label = "Companion Mode" if cfg.get("mode") == "companion" else "Self-Learner Mode"
    learner_name = html.escape(str(learner.get("name", "Learner")))
    learner_goal = html.escape(str(learner.get("goal", "")))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <title>StudyStack Board · {learner_name}</title>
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
      <div class="eyebrow">StudyStack · {mode_label} · As of {as_of.isoformat()}</div>
      <h1>{learner_name}</h1>
      <p class="goal">{learner_goal}</p>
    </div>
    <button type="button" class="theme-btn" id="theme-toggle">Toggle Light / Dark</button>
  </header>

  <section class="kpis" aria-label="Vault overview">
    <div class="kpi"><b>Focus Pool (WIP)</b><div class="num">{len(focus_cards)} / {focus_cap}</div><div class="sub">Hard cap active</div></div>
    <div class="kpi"><b>Active Bottlenecks</b><div class="num">{len(active_items)}</div><div class="sub">Across {len(subjects)} subject(s)</div></div>
    <div class="kpi"><b>Graduated (4/5+)</b><div class="num">{graduated_count}</div><div class="sub">Verified unhinted</div></div>
    <div class="kpi"><b>Ledger Health</b><div class="num">{ledger_pct}%</div><div class="sub">{data['ledger_chars']:,} / {weakness_cap:,} chars</div></div>
    <div class="kpi"><b>Human Rhythm</b><div class="num">{rhythm.get('daily_budget_minutes', 75)}m</div><div class="sub">Stop {html.escape(str(rhythm.get('stop_time', '22:00')))} · Rest: {rest_labels}</div></div>
  </section>

  <h2>Active Focus Pool</h2>
  <section class="focus-grid">{''.join(focus_html_parts)}</section>

  <h2>Subjects</h2>
  <section class="sub-grid">{''.join(subject_cards_html)}</section>

  <h2>Last 14 Days &amp; Evidence Feed</h2>
  <section class="panel">
    <div class="strip" aria-label="14 day activity">{''.join(strip_cells)}</div>
    <ul class="feed">{recent_rows}</ul>
  </section>

  <h2>Graduated &amp; Merged History</h2>
  <section class="panel">
    <table>
      <thead><tr><th>ID</th><th>Skill</th><th>Level</th><th>Closure</th></tr></thead>
      <tbody>{closed_rows}</tbody>
    </table>
  </section>

  <footer>Generated strictly from single-source vault files by StudyStack build_board.py · Offline single-file HTML.</footer>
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


def build_board(root: Path, out_path: Path, as_of: date | None = None) -> Path:
    data = parse_vault_data(root, as_of or date.today())
    html_text = render_board_html(data)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_text, encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build offline StudyStack visual dashboard (board.html).")
    ap.add_argument("--root", default=".", help="Path to StudyStack learner vault root.")
    ap.add_argument("--out", default=None, help="Output HTML path (default: <root>/board.html).")
    ap.add_argument("--as-of", default=None, help="Reference date YYYY-MM-DD (default: today).")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    out_path = Path(args.out).resolve() if args.out else (root / "board.html")
    as_of = datetime.strptime(args.as_of, "%Y-%m-%d").date() if args.as_of else date.today()
    try:
        built = build_board(root, out_path, as_of=as_of)
    except Exception as exc:
        print(f"BAD {root}: {exc}", file=sys.stderr)
        return 1
    print(f"OK  built board {built} ({built.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

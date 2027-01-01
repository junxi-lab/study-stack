"""Render the exact read-only planner result for both standalone and embedded boards."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser


class TaskIDs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "data-task-id":
                self.ids[value] += 1


def verify_board(plan, html):
    expected = Counter(row["task_id"] for group in ("today", "pending", "blocked") for row in plan[group])
    actual = TaskIDs()
    actual.feed(html)
    actual.close()
    if expected != actual.ids or any(count != 1 for count in expected.values()):
        raise ValueError("board coverage failure: missing or duplicated task ID")


def render_agenda(plan, config):
    zh = config.get("language", "en").startswith("zh")

    def tr(cn, en):
        return cn if zh else en

    labels = {
        "fresh-attempt": tr("换题独立做", "Fresh task"),
        "full-check": tr("完整验收", "Full check"),
        "spaced-check": tr("隔期回查", "Retention"),
        "review-due-cards": tr("到期卡片", "Due cards"),
        "recall-then-mix": tr("先回想再混练", "Recall then mix"),
        "closed-recall": tr("闭卷回忆", "Recall"),
        "probe": tr("先测一下", "Probe"),
        "teach": tr("讲解", "Teach"),
        "fade": tr("逐步撤提示", "Fade support"),
        "mixed-transfer": tr("混合迁移", "Mixed transfer"),
        "repair-then-recall": tr("补讲后回忆", "Repair then recall"),
        "bidirectional-recall": tr("双向回忆", "Bidirectional recall"),
        "small-set": tr("小组练习", "Small set"),
        "diagnose": tr("诊断首错", "Diagnose"),
        "awaiting-correction": tr("待交订正", "Awaiting correction"),
        "awaiting-response": tr("待回收", "Awaiting response"),
        "next-mix": tr("待随练", "Next mixed set"),
        "no-study-day": tr("无可用学习日", "No study day"),
        "deadline": tr("截止日前排不下", "Deadline conflict"),
        "exceeds-daily-budget": tr("超过单日预算", "Over daily budget"),
        "budget": tr("预算顺延", "Budget deferral"),
        "rest": tr("休息日顺延", "Rest day"),
        "same-weakness": tr("同项错开", "Same skill"),
    }
    names = {s["slug"]: s["name"] for s in config["subjects"]}
    today = date.fromisoformat(str(plan["as_of"]))
    end = today + timedelta(days=7)
    groups = defaultdict(list)
    for row in plan["today"]:
        groups[today].append(row)
    for row in plan["pending"]:
        groups[date.fromisoformat(str(row["next_date"]))].append(row)
    corrections, waits, conflicts = [], [], []
    for row in plan["blocked"]:
        if row["reason"] == "awaiting-correction":
            corrections.append(row)
        elif row["reason"] in ("awaiting-response", "next-mix"):
            waits.append(row)
        else:
            conflicts.append(row)

    def task(row, scheduled=True):
        due = date.fromisoformat(str(row["due"]))
        key = escape(row["task_id"], quote=True)
        prefix = f'#{row["wid"]} ' if row.get("wid") else ""
        text = escape(prefix + row["block"])
        label = labels.get(row["action"], row["action"])
        reason = row.get("reason")
        if reason in labels:
            note = labels[reason]
            label = f"{label} · {note}" if scheduled else note
        overdue = scheduled and due < today
        if overdue or (scheduled and reason in ("budget", "rest", "same-weakness")):
            label += tr(f" · 原定 {due:%m/%d}", f" · due {due}")
        if row["action"] == "awaiting":
            label += tr(f" · {due:%m/%d}", f" · {due}")
        if row.get("deadline"):
            label += tr(" · 须早于 ", " · before ") + str(row["deadline"])
        mins = str(row["minutes"]) + " min" if scheduled else ""
        flag = "late" if overdue or (not scheduled and row in conflicts) else ""
        return (f'<div class="ss-entry {flag}" data-task-id="{key}">'
                f'<div><b>{text}</b><small>{escape(names[row["subject"]])} · {escape(label)}</small></div>'
                f'<span>{mins}</span></div>')

    def group(title, rows, scheduled=True, expanded=True):
        minutes = f' · {sum(r["minutes"] for r in rows)} min' if scheduled else ""
        count = tr(f"{len(rows)} 项", str(len(rows)))
        return (f'<details class="ss-day"{" open" if expanded else ""}>'
                f'<summary>{escape(title)}<span>{count}{minutes}</span></summary>'
                + "".join(task(row, scheduled) for row in rows) + '</details>')

    boxes = []
    if groups.get(today):
        boxes.append(group(tr("今天", "Today"), groups[today]))
    else:
        empty = tr("休息日", "Rest day") if plan["rest_day"] else tr("今天没有排入任务", "No tasks scheduled today")
        boxes.append(f'<div class="ss-day ss-empty">{empty}</div>')
    upcoming = []
    for day in sorted(groups):
        if day > today:
            label = tr(f"{day:%m/%d} 周{'一二三四五六日'[day.weekday()]}", day.isoformat())
            if day == today + timedelta(days=1):
                label = tr("明天 · ", "Tomorrow · ") + label
            if day > end:
                label += tr(" · 以后", " · Later")
            target = boxes if day == today + timedelta(days=1) and len(groups.get(today, [])) < 4 else upcoming
            target.append(group(label, groups[day], expanded=day <= end))
    if conflicts:
        boxes.insert(1, group(tr("排程冲突", "Blocked"), conflicts, False))
    if corrections:
        boxes.insert(2 if conflicts else 1, group(tr("待交订正", "Awaiting corrections"), corrections, False, expanded=True))
    if waits:
        boxes.append(group(tr("待回收或随练", "Awaiting work"), waits, False))

    columns = f'<div>{"".join(boxes)}</div>'
    if upcoming:
        columns += f'<div class="ss-upcoming">{"".join(upcoming)}</div>'

    report = plan.get("card_learning", {})
    warnings = report.get("warnings", [])
    missing = report.get("missingSubjects", [])
    if not report:
        cards = tr("未读取记忆卡", "Cards not queried")
    elif report.get("status") != "ok":
        cards = tr("记忆卡读取失败，数量未知", "Card data unavailable")
    elif warnings:
        codes = {"partial_sync_possible": tr("可能尚未同步完成", "Sync may be incomplete")}
        reason = ", ".join(codes.get(code, code) for code in warnings)
        cards = tr("记忆卡数据不完整，暂停自动排卡", "Card scheduling paused") + f" ({reason})"
    elif report.get("detail") != "card":
        cards = tr("仅有分组统计，未自动排卡", "Group counts only")
    else:
        cards = tr("已核对到期卡片", "Due cards checked")
    if missing:
        cards += tr(" · 未映射，数量未知 ", " · Unmapped, unknown ") + ", ".join(missing)
    week = [row for day, entries in groups.items() if today < day <= end for row in entries]
    later = len(plan["pending"]) - len(week)
    total = sum(row["minutes"] for row in week)
    title = tr("学习日程", "Study schedule")
    corr_info = tr(f' · 待交订正 {len(corrections)} 项', f' · {len(corrections)} corrections') if corrections else ''
    info = tr(f'未来七天 {len(week)} 项 / {total} 分钟 · 更远 {later} 项{corr_info} · 待跟进 {len(waits)} 项 · 冲突 {len(conflicts)} 项',
              f'Next 7 days {len(week)} / {total} min · Later {later}{corr_info} · {len(waits)} waiting · {len(conflicts)} conflicts')
    return f"""<section class="ss-agenda" aria-label="{title}">
<style>
.ss-agenda {{margin:0 0 18px; color:inherit; font-variant-numeric:tabular-nums}}
.ss-head,.ss-entry,.ss-day summary {{display:flex;align-items:center;justify-content:space-between;gap:10px}}
.ss-head {{flex-wrap:wrap;margin-bottom:12px}}
.ss-head strong {{font-size:17px}}
.ss-head span {{text-wrap:balance;word-break:keep-all}}
.ss-head span,.ss-agenda small {{display:block;font-size:13px;opacity:.8;line-height:1.55}}
.ss-days {{display:grid;gap:0 12px;align-items:start;grid-template-columns:minmax(0,1fr)}}
.ss-upcoming {{columns:2 302px;column-gap:12px}}
@media(min-width:760px) {{
.ss-days:has(.ss-upcoming) {{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
}}
@media(min-width:1000px) {{
.ss-days:has(.ss-upcoming) {{grid-template-columns:minmax(305px,1fr) minmax(0,2fr)}}
}}
.ss-day {{break-inside:avoid;margin-bottom:12px;background:var(--surface-subtle,color-mix(in srgb,currentColor 5%,transparent));border-radius:14px;overflow:hidden}}
.ss-day summary,.ss-empty {{padding:13px 15px;font-size:14px;font-weight:650}}
.ss-day summary {{cursor:pointer;justify-content:flex-start}}
.ss-day summary:before {{content:"›";font-size:17px}}
.ss-day[open] summary:before {{transform:rotate(90deg)}}
.ss-day summary span,.ss-entry span {{margin-left:auto;white-space:nowrap;font-size:12px;font-weight:500}}
.ss-entry {{margin:0 15px;padding:10px 0;border-top:1px solid color-mix(in srgb,currentColor 12%,transparent);font-size:14px;line-height:1.5;overflow-wrap:anywhere}}
.ss-entry.late {{border-left:3px solid var(--coral,#d84944);padding-left:8px}}
.ss-agenda>small {{margin-top:2px;overflow-wrap:anywhere}}
</style>
<div class="ss-head"><strong>{title} · {today}</strong><span>{info}</span></div>
<div class="ss-days">{columns}</div><small>{escape(cards)}</small></section>"""

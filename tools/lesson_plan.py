#!/usr/bin/env python3
"""Read the latest @lesson entries and focus pool into one bounded, read-only day plan."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import date, timedelta
import json
from pathlib import Path
import re

import build_board
import card_learning
from lesson_policy import next_action
from read_vault import content_lines


@dataclass
class Task:
    subject: str
    block: str
    action: str
    due: date
    minutes: int
    source: str
    wid: int | None = None
    deadline: date | None = None
    event: str | None = None
    kind: str | None = None
    focus: bool = False


def iso_day(value: str) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(value)


def parse_lesson(slug: str, day: date, raw: str, source: str) -> Task:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("expected a lesson object")
    block = data.get("block")
    if not isinstance(block, str) or not block.strip():
        raise ValueError("expected a nonempty block")
    event, kind = data.get("event"), data.get("kind", "concept")
    action = next_action(event, kind)
    evidence = data.get("evidence")
    if event != "untested" and not (isinstance(evidence, str) and evidence.strip()):
        raise ValueError("missing evidence")
    minutes, wid = data.get("minutes"), data.get("wid")
    if type(minutes) is not int or minutes <= 0:
        raise ValueError("minutes must be a positive integer")
    if "wid" in data and (type(wid) is not int or wid <= 0):
        raise ValueError("wid must be a positive integer")
    deadline = iso_day(data["deadline"]) if "deadline" in data else None
    due = iso_day(data["due"]) if "due" in data else day
    if event in ("recall-pass", "route-pass", "transfer-pass"):
        due = max(due, day + timedelta(days=1))
    return Task(slug, block.strip(), action, due, minutes, source, wid, deadline, event, kind)


def latest_lessons(root: Path, slug: str, as_of: date) -> list[Task]:
    path = root / slug / "log.md"
    if not path.exists():
        return []
    latest = {}
    for index, line in content_lines(path.read_text(encoding="utf-8").splitlines()):
        match = build_board.LOG_ENTRY_RE.match(line.strip())
        if not match or not re.match(r"@lesson\b", match[2]):
            continue
        source = f"{slug}/log.md:{index + 1}"
        try:
            day = iso_day(match[1])
            if day > as_of:
                continue
            item = parse_lesson(slug, day, match[2][len("@lesson"):], source)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"{source}: {exc}") from exc
        if item.block not in latest or day > latest[item.block][0]:
            latest[item.block] = day, item
    return [task for _, task in latest.values()]


def collect_tasks(root: Path, data: dict, subject: str | None) -> list[Task]:
    subjects = {s["name"]: s["slug"] for s in data["config"]["subjects"]}
    if subject is not None and subject not in subjects.values():
        raise ValueError(f"unknown subject slug: {subject}")
    tasks = [
        task for slug in subjects.values() if subject is None or slug == subject
        for task in latest_lessons(root, slug, data["as_of"]) if task.action != "done"
    ]
    focus = {}
    for card in data["focus_cards"]:
        slug = subjects.get(card.subject)
        if subject is not None and slug != subject:
            continue
        if not slug or not card.wid or card.days_left is None:
            raise ValueError(f"weakness-ledger.md: invalid focus slot {card.slot}")
        focus[slug, card.wid] = card
    linked = set()
    for task in tasks:
        key = task.subject, task.wid
        if key in focus:
            task.focus = True
            linked.add(key)
    for (slug, wid), card in focus.items():
        if (slug, wid) not in linked:
            tasks.append(Task(slug, f"#{wid}", card.next_action, iso_day(card.target_date),
                              10, "weakness-ledger.md", wid, focus=True))
    return tasks


def schedule(tasks: list[Task], as_of: date, rhythm: dict, minutes: int | None) -> dict:
    cap = rhythm.get("daily_budget_minutes", 75)
    if type(cap) is not int or cap < 0 or (minutes is not None and minutes < 0):
        raise ValueError("budget minutes must be nonnegative integers")
    rest = rhythm.get("rest_weekdays", [])
    budget = min(cap, minutes) if minutes is not None else cap
    today, pending, blocked = [], [], []
    available = {as_of: budget}
    scheduled = set()
    for task in sorted(tasks, key=lambda t: (t.deadline or date.max, not t.focus, t.due)):
        item = asdict(task)
        if len(set(rest)) == 7:
            blocked.append(dict(item, reason="no-study-day"))
            continue
        if task.minutes > cap:
            blocked.append(dict(item, reason="exceeds-daily-budget"))
            continue
        day = max(as_of, task.due)
        reason = "future" if day > as_of else "rest"
        while task.deadline is None or day < task.deadline:
            key = day, task.subject, task.wid
            if day.weekday() not in rest:
                if key in scheduled:
                    reason = "same-weakness"
                elif task.minutes > available.get(day, cap):
                    reason = "budget"
                else:
                    available[day] = available.get(day, cap) - task.minutes
                    if task.wid:
                        scheduled.add(key)
                    if day == as_of:
                        today.append(item)
                    else:
                        pending.append(dict(item, reason=reason, next_date=day))
                    break
            day += timedelta(days=1)
        else:
            blocked.append(dict(item, reason="deadline"))
    return {
        "as_of": as_of, "budget_minutes": budget, "rest_day": as_of.weekday() in rest,
        "today": today, "pending": pending, "blocked": blocked,
    }


def card_tasks(report, day, options):
    if report["status"] != "ok" or report["warnings"] or report["detail"] != "card":
        return []
    minutes = options.get("minutes_per_subject", 5)
    if type(minutes) is not int or minutes < 0:
        raise ValueError("minutes_per_subject must be a nonnegative integer")
    if not minutes:
        return []
    subjects = sorted(report["subjects"].items(), key=lambda pair: (
        -pair[1]["overdue"], -len(pair[1]["repeatCards"]), -pair[1]["due"]))
    return [Task(slug, f"InkBrook ({item['due']})", "review-due-cards", day, minutes,
                 "get_card_learning", kind="flashcards")
            for slug, item in subjects if item["due"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--as-of", type=iso_day, default=date.today())
    parser.add_argument("--subject", help="Configured subject slug")
    parser.add_argument("--minutes", type=int, help="Lower today's configured budget")
    parser.add_argument("--offline", action="store_true", help="Skip optional MCP reads")
    args = parser.parse_args()
    try:
        data = build_board.parse_vault_data(args.root, args.as_of)
        tasks = collect_tasks(args.root, data, args.subject)
        report = None if args.offline else card_learning.load(data["config"], args.as_of, args.subject)
        if report:
            tasks.extend(card_tasks(report, args.as_of, data["config"]["flashcards"]["learning"]))
        plan = schedule(tasks, args.as_of, data["config"].get("rhythm", {}), args.minutes)
        if report:
            plan["card_learning"] = card_learning.finish(report)
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(plan, default=date.isoformat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

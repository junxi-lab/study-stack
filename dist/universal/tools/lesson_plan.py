#!/usr/bin/env python3
"""Read the latest @lesson entries and focus pool into one bounded, read-only day plan."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
from datetime import date, timedelta
import json
from pathlib import Path

import build_board
import card_learning
from lesson_records import Task, check_obligations, iso_day, latest_lessons


def collect_tasks(root: Path, data: dict, subject: str | None) -> list[Task]:
    subjects = {s["name"]: s["slug"] for s in data["config"]["subjects"]}
    if subject is not None and subject not in subjects.values():
        raise ValueError(f"unknown subject slug: {subject}")
    cfg = data["config"].get("planning")
    start = iso_day(cfg["start"]) if cfg else None
    strict = start and data["as_of"] >= start
    require_from = iso_day(cfg["require_handoff_from"]) if strict else None
    records = [
        task for slug in subjects.values() if subject is None or slug == subject
        for task in latest_lessons(root, slug, data["as_of"], require_from)
    ]
    if strict:
        check_obligations(data, records, start, subject)
    tasks = [t for t in records if t.action not in ("done", "retired")]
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
        if task.track == "correction":
            continue
        key = task.subject, task.wid
        if key in focus:
            task.focus = True
            linked.add(key)
    for (slug, wid), card in focus.items():
        if (slug, wid) not in linked:
            tasks.append(Task(slug, f"#{wid}", card.next_action, iso_day(card.target_date),
                              10, "weakness-ledger.md", wid, focus=True, task_id=f"{slug}:w{wid}"))
    return tasks


def schedule(tasks: list[Task], as_of: date, rhythm: dict, minutes: int | None) -> dict:
    cap = rhythm.get("daily_budget_minutes", 75)
    if type(cap) is not int or cap < 0 or (minutes is not None and minutes < 0):
        raise ValueError("budget minutes must be nonnegative integers")
    rest = rhythm.get("rest_weekdays", [])
    budget = min(cap, minutes) if minutes is not None else cap
    today, pending, blocked = [], [], []
    available = {as_of: budget}
    # Each exercise uses one time slot. Its targets still have independent evidence and IDs.
    batches = {}
    for task in tasks:
        key = (task.subject, task.exercise, task.due) if task.exercise else task.task_id
        batches.setdefault(key, []).append(task)

    def priority(batch):
        return (min(t.deadline or date.max for t in batch), not any(t.focus for t in batch), batch[0].due)

    scheduled = set()
    for batch in sorted(batches.values(), key=priority):
        task = batch[0]
        items = [asdict(t) for t in batch]
        if task.action in ("awaiting", "mixed"):
            if task.action == "awaiting":
                reason = "awaiting-correction" if task.track == "correction" else "awaiting-response"
            else:
                reason = "next-mix"
            blocked.append(dict(items[0], reason=reason))
            continue
        if len(set(rest)) == 7:
            blocked.extend(dict(item, reason="no-study-day") for item in items)
            continue
        duration = sum(t.minutes for t in batch)
        if duration > cap:
            blocked.extend(dict(item, reason="exceeds-daily-budget") for item in items)
            continue
        day = max(as_of, task.due)
        reason = "future" if day > as_of else "rest"
        deadline = min((t.deadline for t in batch if t.deadline), default=None)
        while deadline is None or day < deadline:
            keys = {(day, t.subject, t.wid) for t in batch if t.wid}
            if day.weekday() not in rest:
                if keys & scheduled:
                    reason = "same-weakness"
                elif duration > available.get(day, cap):
                    reason = "budget"
                else:
                    available[day] = available.get(day, cap) - duration
                    scheduled.update(keys)
                    if day == as_of:
                        today.extend(items)
                    else:
                        pending.extend(dict(item, reason=reason, next_date=day) for item in items)
                    break
            elif reason == "future":
                reason = "rest"
            day += timedelta(days=1)
        else:
            blocked.extend(dict(item, reason="deadline") for item in items)
    coverage = verify_coverage(tasks, today + pending + blocked)
    return {
        "coverage": coverage,
        "as_of": as_of, "budget_minutes": budget, "rest_day": as_of.weekday() in rest,
        "today": today, "pending": pending, "blocked": blocked,
    }


def verify_coverage(tasks, rows):
    expected = Counter(t.task_id for t in tasks)
    actual = Counter(r["task_id"] for r in rows)
    if any(n != 1 for n in expected.values()) or actual != expected:
        raise ValueError("plan coverage failure: missing or duplicated task ID")
    return {"registered": len(expected), "accounted": len(actual),
            "missing": sum((expected - actual).values()), "duplicates": len(rows) - len(actual)}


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
                 "get_card_learning", kind="flashcards", task_id=f"{slug}:cards")
            for slug, item in subjects if item["due"]]


def make_plan(root, day, subject=None, minutes=None, offline=False):
    data = build_board.parse_vault_data(root, day)
    data.setdefault("as_of", day)
    return plan_from_data(root, data, subject, minutes, offline)


def plan_from_data(root, data, subject=None, minutes=None, offline=False):
    day = data["as_of"]
    tasks = collect_tasks(root, data, subject)
    report = None if offline else card_learning.load(data["config"], day, subject)
    if report:
        tasks.extend(card_tasks(report, day, data["config"]["flashcards"]["learning"]))
    plan = schedule(tasks, day, data["config"].get("rhythm", {}), minutes)
    if report:
        plan["card_learning"] = card_learning.finish(report)
    return plan


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--as-of", type=iso_day, default=date.today())
    parser.add_argument("--subject", help="Configured subject slug")
    parser.add_argument("--minutes", type=int, help="Lower today's configured budget")
    parser.add_argument("--offline", action="store_true", help="Skip optional MCP reads")
    args = parser.parse_args()
    try:
        plan = make_plan(args.root, args.as_of, args.subject, args.minutes, args.offline)
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(plan, default=date.isoformat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

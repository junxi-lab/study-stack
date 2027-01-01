"""Append-only teaching observations and explicit reviews. Never export private evidence."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import json
from pathlib import Path
import re

import build_board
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
    task_id: str = ""
    observed: date | None = None
    revision: int = 1
    exercise: str | None = None
    track: str = "review"

    def __post_init__(self):
        if not self.task_id:
            self.task_id = f"{self.subject}:block:{self.wid or '-'}:{self.block}"


def iso_day(value: str) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(value)


def parse_lesson(slug, day, data, source, strict):
    if not isinstance(data, dict):
        raise ValueError("expected a lesson object")
    block = data.get("block")
    if not isinstance(block, str) or not block.strip():
        raise ValueError("expected a nonempty block")
    event, kind = data.get("event"), data.get("kind", "concept")
    track = data.get("track", "review")
    if track not in ("review", "correction"):
        raise ValueError("invalid lesson track")
    evidence = data.get("evidence")
    if event != "untested" and not (isinstance(evidence, str) and evidence.strip()):
        raise ValueError("missing evidence")
    minutes = data.get("minutes", 1 if event in ("done", "record-only", "retired") else None)
    wid = data.get("wid")
    if type(minutes) is not int or minutes <= 0:
        raise ValueError("minutes must be a positive integer")
    if "wid" in data and (type(wid) is not int or wid <= 0):
        raise ValueError("wid must be a positive integer")
    revision = data.get("revision", 1)
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")
    deadline = iso_day(data["deadline"]) if "deadline" in data else None
    due = iso_day(data["due"]) if "due" in data else day
    if kind not in ("concept", "vocab"):
        raise ValueError("invalid lesson kind")
    if event in ("review", "awaiting", "mixed", "record-only", "retired"):
        action = data.get("action") if event == "review" else event
        if event == "review" and (action not in ("fresh-attempt", "full-check", "spaced-check")
                                  or "due" not in data or due <= day):
            raise ValueError("review needs a later due date and fresh-attempt/full-check/spaced-check")
        if event in ("record-only", "retired") and not (isinstance(data.get("reason"), str) and data["reason"].strip()):
            raise ValueError("give an explicit reason")
    else:
        action = next_action(event, kind)
    if event in ("recall-pass", "route-pass", "transfer-pass"):
        due = max(due, day + timedelta(days=1))
    if (strict or track == "correction") and event in ("done", "retired", "record-only", "mixed") and ("due" in data or "deadline" in data):
        raise ValueError("this event cannot schedule a due date")
    if (strict or track == "correction") and event == "done" and data.get("result") != "verified":
        raise ValueError("done requires a verified result; use awaiting for unreturned work")
    exercise = data.get("exercise")
    if "exercise" in data and (event != "review" or not isinstance(exercise, str)
                               or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", exercise)):
        raise ValueError("exercise must be a stable review set name")
    identity = data.get("id")
    if "id" in data and (not isinstance(identity, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", identity)):
        raise ValueError("invalid lesson id")
    if track == "correction":
        if not identity:
            raise ValueError("correction requires a stable id")
        if event not in ("awaiting", "done", "retired"):
            raise ValueError("correction only allows awaiting, done, or retired")
        for forbidden in ("action", "exercise", "deadline"):
            if forbidden in data:
                raise ValueError(f"{forbidden} is not allowed on correction track")
        key = f"corr:{identity}"
    elif wid and (strict or event in ("review", "awaiting", "mixed", "retired") or identity):
        key = f"w{wid}"
    elif identity:
        key = "id:" + identity
    elif strict and event != "record-only":
        raise ValueError("give a stable id or wid")
    else:
        # Legacy logs can have several independent blocks for one weakness.
        key = f"block:{wid or '-'}:{block.strip()}"
    return Task(slug, block.strip(), action, due, minutes, source, wid, deadline,
                event, kind, task_id=f"{slug}:{key}", observed=day, revision=revision,
                exercise=exercise, track=track)


_ANCHOR = re.compile(r"""<a\s+id=["']([^"']+)["']\s*>\s*</a>""")


def latest_lessons(root: Path, slug: str, as_of: date, require_from: date | None = None, *, text=None) -> list[Task]:
    path = root / slug / "log.md"
    if not path.exists():
        if require_from:
            raise ValueError(f"{slug}/log.md: missing subject log")
        return []
    latest = {}
    versions = {}
    anchors = {}
    referenced = {}
    required = {}
    current = None
    if text is None:
        text = path.read_text(encoding="utf-8")
    for index, line in content_lines(text.splitlines()):
        source = f"{slug}/log.md:{index + 1}"
        match = build_board.LOG_ENTRY_RE.match(line.strip())
        if not match:
            if line.lstrip().startswith(("@lesson", "- @lesson")):
                raise ValueError(f"{source}: @lesson requires a dated bullet")
            if current and line.startswith((" ", "\t")):
                required[current][1].update(re.findall(r"(?<![a-zA-Z0-9/])#(\d+)(?![a-zA-Z0-9])", line))
            continue
        current = None
        body = match[2].strip()
        if not re.match(r"@lesson\b", body):
            if re.match(r"@lesson|<a [^>]+></a>\s*@lesson", body):
                raise ValueError(f"{source}: place @lesson immediately after the date")
            if not require_from:
                continue
            day = iso_day(match[1])
            key = _ANCHOR.search(line)
            if key:
                anchor = "#" + key[1]
                anchors.setdefault(anchor, []).append(day)
            if require_from <= day <= as_of:
                if not key:
                    raise ValueError(f"{source}: add a stable evidence anchor and @lesson handoff")
                current = anchor
                required[current] = (source, set(re.findall(r"(?<![a-zA-Z0-9/])#(\d+)(?![a-zA-Z0-9])", body)))
            continue
        try:
            day = iso_day(match[1])
            if day > as_of:
                continue
            data = json.loads(body[len("@lesson"):])
            item = parse_lesson(slug, day, data, source, bool(require_from))
            if require_from:
                anchor = data.get("evidence")
                if not isinstance(anchor, str) or not re.fullmatch(r"#[^\s#]+", anchor):
                    raise ValueError("evidence must point to a dated log anchor")
                referenced.setdefault((anchor, day), set()).add(str(item.wid))
            if item.event == "record-only":
                continue
            if require_from or item.track == "correction" or item.event in ("review", "awaiting", "mixed", "retired"):
                version = (item.task_id, day, item.revision)
                if version in versions and versions[version] != data:
                    raise ValueError(f"conflicting {item.task_id} on the same day; increment revision")
                versions[version] = data
            previous = latest.get(item.task_id)
            if previous is None or (day, item.revision) > (previous.observed, previous.revision):
                latest[item.task_id] = item
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"{source}: {exc}") from exc
    if require_from:
        for item in latest.values():
            if item.action == "done" and any(
                key == item.task_id and day == item.observed and data["event"] == "review"
                for (key, day, _), data in versions.items()
            ):
                raise ValueError(f"{item.source}: a same-day answer cannot close a delayed review")
    for anchor, day in referenced:
        if anchors.get(anchor) != [day]:
            raise ValueError(f"{slug}/log.md: {day} needs one matching evidence anchor {anchor}")
    for anchor, (source, numbers) in required.items():
        found = referenced.get((anchor, anchors[anchor][0]), set())
        if not found or numbers - found:
            missing = sorted("#" + n for n in numbers - found)
            raise ValueError(f"{source}: missing @lesson handoff for {anchor} {missing}")
    return list(latest.values())


def check_obligations(data, records, start, subject):
    """Cross-check independent ledger commitments. Text can flag a gap, never create a grade or task."""
    subjects = {s["name"]: s["slug"] for s in data["config"]["subjects"]}
    by_wid = {}
    corrections = []
    for item in records:
        if item.track == "correction":
            corrections.append(item)
            continue
        if item.wid:
            if item.wid in by_wid:
                raise ValueError(f"#{item.wid}: conflicting subjects or task IDs")
            by_wid[item.wid] = item
    active = {row.wid: subjects[row.subject] for row in data["active_items"]}
    closed = {row.wid: row for row in data["closed_items"]}
    issues = []
    for wid, task in by_wid.items():
        if wid not in active and wid not in closed:
            issues.append(f"#{wid} unknown weakness")
        if wid in closed and closed[wid].slug and closed[wid].slug != task.subject:
            issues.append(f"#{wid} wrong archive subject")
        if wid in active and active[wid] != task.subject:
            issues.append(f"#{wid} wrong subject")
    for item in corrections:
        if item.wid is None:
            continue
        wid = item.wid
        if wid not in active and wid not in closed:
            issues.append(f"#{wid} unknown weakness")
        if wid in closed and closed[wid].slug and closed[wid].slug != item.subject:
            issues.append(f"#{wid} wrong archive subject")
        if wid in active and active[wid] != item.subject:
            issues.append(f"#{wid} wrong subject")
        if wid in active:
            mastery = by_wid.get(wid)
            if mastery is None:
                issues.append(f"#{wid} correction requires an active independent mastery follow-up")
            elif item.action == "awaiting" and mastery.action in ("done", "retired"):
                issues.append(f"#{wid} correction requires an active independent mastery follow-up")
            elif (item.action in ("done", "retired")
                  and mastery.action in ("done", "retired")
                  and mastery.observed <= item.observed):
                issues.append(f"#{wid} correction requires an active independent mastery follow-up")

    def require(wid, due, slug=None, *, focus=False, retention=False):
        if subject and subject != slug and not (slug is None and wid in by_wid):
            return
        task = by_wid.get(wid)
        if not task or (slug and task.subject != slug):
            issues.append(f"#{wid} missing @lesson ({due})")
        elif focus and (task.action in ("done", "retired") or task.due != due):
            issues.append(f"#{wid} focus date/state conflict ({due})")
        elif retention and task.action != "retired" and task.due < due:
            issues.append(f"#{wid} retention before {due}")
        elif not retention and not focus and task.due != due and task.observed < due and task.action != "retired":
            issues.append(f"#{wid} dated verification conflict ({due})")

    for row in data["focus_cards"]:
        require(row.wid, iso_day(row.target_date), subjects.get(row.subject), focus=True)
    for row in data["active_items"]:
        for token in re.findall(r"(?<![\d-])(?:\d{4}-)?\d{2}-\d{2}(?![\d-])", row.next_check):
            if len(token) == 5:
                # Resolve legacy month/day text in the year straddling the migration.
                year = start.year + int(start.month >= 7 and int(token[:2]) < 7)
                token = f"{year}-{token}"
            due = iso_day(token)
            if due >= start:
                require(row.wid, due, subjects[row.subject])
    for wid, row in closed.items():
        if row.level == "4/5" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", row.closure):
            due = iso_day(row.closure) + timedelta(days=14)
            if due >= start:
                require(wid, due, row.slug, retention=True)
    if issues:
        raise ValueError("review audit: " + "; ".join(issues))

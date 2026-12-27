"""Read InkBrook learning evidence for the current vault. Never modify cards or grades."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import sys

from card_mcp import connect, page_rows


def pages(invoke, tool, summary, **args):
    field = "records" if tool == "get_learning_records" else "cards"
    cursors = set()
    while True:
        page = invoke(tool, **args)
        if (page["scope"] != summary["scope"] or any(
                page["freshness"][k] != summary["freshness"][k]
                for k in ("accountTimezone", "serverLastWriteAt"))):
            raise ValueError("MCP scope or data changed during pagination")
        if field == "cards" and page["asOfDate"] != summary["cardCounts"]["asOfDate"]:
            raise ValueError("MCP learning day changed during pagination")
        rows, cursor = page_rows(page, field, cursors)
        yield from rows
        if cursor is None:
            return
        args["cursor"] = cursor


def subject_map(config, scope):
    aliases = config["flashcards"]["learning"].get("subjects", {})
    mapping = {}
    missing = []
    for sub in config["subjects"]:
        slug = sub["slug"]
        target = aliases.get(slug, sub["name"])
        ids = [s["subjectId"] for s in scope["subjects"] if target in (s["subjectId"], s["name"])]
        if not ids:
            missing.append(slug)
            continue
        if len(ids) != 1 or ids[0] in mapping:
            raise ValueError("Ambiguous MCP subject mapping. Use distinct subject IDs.")
        mapping[ids[0]] = slug
    if not mapping:
        raise ValueError("No authorized subjects matched this vault")
    return mapping, missing


def analyze(invoke, config, day, subject=None):
    start = (day - timedelta(days=6)).isoformat()
    end = day.isoformat()
    args = dict(fromDate=start, toDate=end)
    summary = invoke("get_learning_summary", **args)
    scoped = summary["scope"]["subjects"]
    authorized = {s["subjectId"] for s in scoped}
    if len(authorized) != len(scoped) or any(not isinstance(s, str) or not s.strip() for s in authorized):
        raise ValueError("Invalid MCP subject scope")
    mapping, missing = subject_map(config, summary["scope"])
    if subject is not None:
        mapping = {sid: slug for sid, slug in mapping.items() if slug == subject}
        if not mapping:
            raise ValueError("Subject not mapped or outside learning scope")
        missing = []
    counts = summary["cardCounts"]
    current = counts["asOfDate"] == end
    detailed = current and summary.get("cardLearningAvailable") is True
    stats = {slug: dict(reviews=0, forgot=0, remembered=0, todayReviews=0, todayForgot=0,
                        unlinked=0, due=0 if detailed else None, overdue=0 if detailed else None,
                        repeatCards=[] if detailed else None, repeatGroups=[]) for slug in mapping.values()}
    states = {}
    if detailed:
        for card in pages(invoke, "get_card_learning", summary, limit=100):
            cid = card["cardId"]
            if card["subjectId"] not in authorized or type(card["inReview"]) is not bool:
                raise ValueError("Invalid card state or subject outside MCP scope")
            if not isinstance(cid, str) or not cid.strip():
                raise ValueError("Missing card ID")
            if cid in states:
                raise ValueError("Duplicate card in MCP snapshot")
            states[cid] = card
            slug = mapping.get(card["subjectId"])
            if slug and card["inReview"] and card["dueDay"]:
                due = date.fromisoformat(card["dueDay"])
                stats[slug]["due"] += int(due <= day)
                stats[slug]["overdue"] += int(due < day)
        if len(states) != counts["total"]:
            raise ValueError("Incomplete card snapshot")

    seen = set()
    misses = defaultdict(set)
    groups = defaultdict(set)
    for row in pages(invoke, "get_learning_records", summary, limit=50, includeOpenQuestions=False, **args):
        if row["kind"] != "review":
            continue
        if row["recordId"] in seen or not start <= row["date"] <= end:
            raise ValueError("Duplicate or out-of-window MCP review")
        seen.add(row["recordId"])
        if row["subjectId"] not in authorized:
            raise ValueError("Review outside MCP scope")
        cid = row.get("cardId")
        card = states.get(cid)
        if card and (card["subjectId"], card["groupId"]) != (row["subjectId"], row["groupId"]):
            raise ValueError("Review and card scope disagree")
        slug = mapping.get(row["subjectId"])
        if not slug:
            continue
        item = stats[slug]
        item["reviews"] += 1
        item["todayReviews"] += int(row["date"] == end)
        if not cid:
            item["unlinked"] += 1
        if row.get("rating") == 3:
            item["remembered"] += 1
        if row.get("rating") != 1:
            continue
        item["forgot"] += 1
        item["todayForgot"] += int(row["date"] == end)
        if row.get("groupId"):
            groups[slug, row["groupId"]].add(row["date"])
        if card and card["inReview"]:
            introduced = card["introducedAt"]
            reviewed = datetime.fromisoformat(row["recordedAt"].replace("Z", "+00:00"))
            if introduced is None or round(reviewed.timestamp() * 1000) >= introduced:
                misses[slug, cid].add(row["date"])
    if len(seen) != summary["reviewCount"]:
        raise ValueError("Incomplete review history")
    for (slug, gid), days in sorted(groups.items()):
        if len(days) >= 2:
            stats[slug]["repeatGroups"].append(dict(groupId=gid, days=len(days)))
    for (slug, cid), days in sorted(misses.items()):
        if len(days) >= 2:
            card = states[cid]
            stats[slug]["repeatCards"].append(dict(days=len(days), **{
                k: card[k] for k in ("cardId", "groupId", "forgotCount", "fsrsLapses",
                                     "lastReviewedAt", "nextReviewDate", "dueDay")}))
    fresh = summary["freshness"]
    mapped = sum(item["reviews"] for item in stats.values())
    return dict(status="ok", fromDate=start, toDate=end, timezone=fresh["accountTimezone"],
                lastWrite=fresh["serverLastWriteAt"], warnings=[x["code"] for x in fresh.get("warnings", [])],
                detail="card" if detailed else "group", missingSubjects=missing, subjects=stats,
                scopeMode=summary["scope"]["mode"], mappedReviews=mapped,
                unmappedReviews=len(seen) - mapped if subject is None else None,
                scopeCardCounts=counts if current and subject is None else None)


def load(config, day, subject=None):
    flashcards = config.get("flashcards")
    options = flashcards.get("learning") if isinstance(flashcards, dict) else None
    if not isinstance(options, dict) or options.get("enabled") is not True:
        return None
    try:
        if not isinstance(options.get("server"), str) or not options["server"].strip():
            raise ValueError("Configure an authorized MCP server name")
        with connect(options["server"]) as invoke:
            return analyze(invoke, config, day, subject)
    except TimeoutError:
        return dict(status="unavailable", reason="MCP timed out")
    except OSError:
        return dict(status="unavailable", reason="Check Codex CLI, network and authorization")
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return dict(status="unavailable", reason="Check MCP authorization, mapping and snapshot consistency")


def finish(report):
    if report["status"] != "ok":
        return report
    # The session receipt contains no card IDs, questions, answers or raw events.
    return {**report, "subjects": {
        slug: {k: len(v) if isinstance(v, list) else v for k, v in item.items()}
        for slug, item in report["subjects"].items()
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    parser.add_argument("--subject")
    parser.add_argument("--finish", action="store_true")
    args = parser.parse_args()
    config = json.loads((args.root / "study.config.json").read_text(encoding="utf-8"))
    report = load(config, args.as_of, args.subject)
    if report is None:
        print('{"status":"disabled"}')
        return
    print(json.dumps(finish(report) if args.finish else report, ensure_ascii=False, indent=2))
    if report["status"] != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()

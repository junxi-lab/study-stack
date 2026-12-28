#!/usr/bin/env python3
"""Preview or prepend one subject's dated @lesson handoffs from a JSON array on stdin."""
import argparse
from datetime import date
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import NamedTemporaryFile

import build_board
import check_vault
from lesson_records import check_obligations, iso_day, latest_lessons
from read_vault import content_lines


def register(root, subject, day, rows, *, apply=False):
    config, errors = check_vault.load_config(root)
    if errors:
        raise ValueError("; ".join(errors))
    if subject not in {s["slug"] for s in config["subjects"]}:
        raise ValueError("Unknown subject")
    if day > date.today():
        raise ValueError("Use the observation date, never a future appointment")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError("Expected a nonempty JSON array of handoffs")
    path = root / subject / "log.md"
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Expected a regular log inside this vault")
    before = path.read_bytes()
    text = before.decode("utf-8")
    header, newline, body = text.partition("\n")
    if not newline or not header.strip():
        raise ValueError("Expected a log header")
    prefix = f"- {day}: @lesson "
    def canonical(row):
        return json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False)

    existing = set()
    for _, line in content_lines(text.splitlines()):
        match = build_board.LOG_ENTRY_RE.match(line.strip())
        if match and match[1] == day.isoformat() and match[2].startswith("@lesson"):
            existing.add(canonical(json.loads(match[2][len("@lesson"):])))
    additions = []
    for row in rows:
        key = canonical(row)
        if key not in existing:
            additions.append(prefix + json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
            existing.add(key)
    after = header + "\n" + "".join("\n" + s for s in additions) + ("\n" if additions else "") + body
    options = config.get("planning")
    first = iso_day(options["require_handoff_from"]) if options else None
    current = latest_lessons(root, subject, date.today(), first, text=after)
    if options and date.today() >= iso_day(options["start"]):
        data = build_board.parse_vault_data(root, date.today())
        check_obligations(data, current, iso_day(options["start"]), subject)
    if apply and additions:
        with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(after.encode("utf-8"))
        candidate = Path(tmp.name)
        try:
            candidate.chmod(stat.S_IMODE(path.stat().st_mode))
            if path.read_bytes() != before:
                raise ValueError("Log changed, re-read before retrying")
            os.replace(candidate, path)
        finally:
            candidate.unlink(missing_ok=True)
    return {"subject": subject, "date": day.isoformat(), "added" if apply else "would_add": len(additions),
            "open": [t.task_id for t in current if t.action not in ("done", "retired")]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--subject", required=True)
    parser.add_argument("--date", type=iso_day, default=date.today())
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        receipt = register(args.root, args.subject, args.date, json.load(sys.stdin), apply=args.apply)
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == "__main__":
    main()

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

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEMPLATE_CONFIG = REPO_ROOT / "templates" / "study.config.json"


def _write_if_needed(path: Path, content: str, force: bool) -> bool:
    if path.exists() and not force:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def build_weakness_ledger(config: dict) -> str:
    limits = config.get("limits", {})
    focus_max = limits.get("focus_pool_max", 5)
    focus_sub = limits.get("focus_per_subject_max", 2)
    lines = [
        "# Weakness Ledger",
        "",
        f"> Single source of truth for active bottlenecks (WIP cap: <= {focus_max} total, <= {focus_sub} per subject). "
        "Raw grading steps belong in `<subject>/log.md`.",
        "",
        "## Rubric (0-5)",
        "",
        "| Level | Evidence Standard |",
        "|---|---|",
        "| `unlocated` | Blank or process-less miss; ask 1-2 neutral diagnostic cues on a clean figure |",
        "| `0/5` | Core concept or symbol not recognized |",
        "| `1/5` | First unhinted attempt fails or only fixed verbatim after seeing example |",
        "| `2/5` | Completed with guidance/hints or same-day right after lesson |",
        "| `3/5` | 1 verified unhinted pass (fresh variant, 90s flash drill, or FIRe) |",
        "| `4/5` | Graduated: >=2 unhinted passes on distinct dates (>=1 full task/FIRe); move below |",
        "| `5/5` | Retained cleanly on delayed spiral check >=14 days after 4/5 |",
        "",
        f"## Active Focus Pool (Cap {focus_max}, <= {focus_sub} per subject)",
        "",
        "| Slot | Subject | Skill | Level | Next Action & Channel | Target Date |",
        "|---|---|---|---|---|---|",
        "",
    ]
    for sub in config.get("subjects", []):
        lines.extend([
            f"## {sub['name']}",
            "",
            "| ID | Target Skill | Level | Latest Evidence & Source | Next Verification |",
            "|---|---|---|---|---|",
            "",
        ])
    lines.extend([
        "## Closed or Merged",
        "",
        "| ID | Target Skill | Level at Close | Graduated Date or Merged Into | Evidence |",
        "|---|---|---|---|---|",
        "",
    ])
    return "\n".join(lines)


def build_weakness_archive() -> str:
    return "\n".join([
        "# Weakness Archive",
        "",
        "> Historical graduated and merged items rolled over from `weakness-ledger.md`.",
        "",
        "## Archived Closed or Merged",
        "",
        "| ID | Target Skill | Level at Close | Graduated Date or Merged Into | Evidence |",
        "|---|---|---|---|---|",
        "",
    ])


def build_subject_profile(sub: dict, config: dict, today_str: str) -> str:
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


def build_subject_ledger(sub: dict) -> str:
    return "\n".join([
        f"# {sub['name']} — Active Ledger",
        "",
        "> Working notes for current topics, prior-route probe passes, and upcoming verification plans.",
        "",
        "## Current Queue",
        "- *(Empty — run `/study-mode` on a new topic or completed problem set to populate.)*",
        "",
    ])


def build_subject_log(sub: dict, today_str: str) -> str:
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
    if _write_if_needed(root / "weakness-archive.md", build_weakness_archive(), force):
        created.append(root / "weakness-archive.md")

    for sub in config.get("subjects", []):
        sub_dir = root / sub["slug"]
        (sub_dir / "lessons").mkdir(parents=True, exist_ok=True)
        if _write_if_needed(sub_dir / "profile.md", build_subject_profile(sub, config, today_str), force):
            created.append(sub_dir / "profile.md")
        if _write_if_needed(sub_dir / "ledger.md", build_subject_ledger(sub), force):
            created.append(sub_dir / "ledger.md")
        if _write_if_needed(sub_dir / "log.md", build_subject_log(sub, today_str), force):
            created.append(sub_dir / "log.md")

    return created


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Scaffold a clean StudyStack learner vault.")
    ap.add_argument("--root", default=".", help="Target directory for the learner vault.")
    ap.add_argument("--config", default=None, help="Existing study.config.json path (otherwise uses template).")
    ap.add_argument("--mode", choices=("self", "companion"), default=None, help="Override mode when generating from template.")
    ap.add_argument("--subjects", default=None, help="Comma-separated slug:Name pairs, e.g. maths:Mathematics,physics:Physics.")
    ap.add_argument("--rest-weekdays", default=None, help="Comma-separated weekday ints 0=Mon..6=Sun, e.g. 4 for Friday.")
    ap.add_argument("--force", action="store_true", help="Overwrite existing files.")
    args = ap.parse_args(argv)

    cfg_src = Path(args.config) if args.config else DEFAULT_TEMPLATE_CONFIG
    config = json.loads(cfg_src.read_text(encoding="utf-8"))

    if args.mode:
        config["mode"] = args.mode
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

#!/usr/bin/env python3
"""pack_workbuddy.py — Package dist/workbuddy/study-stack/ into a ready-to-import WorkBuddy skill ZIP.

Zero third-party dependencies (Python standard library only). Produces a deterministic
UTF-8 ZIP archive with sorted entries and normalized timestamps.

Default layout (standard Agent Skills / WorkBuddy single-skill folder archive):
  study-stack/SKILL.md
  study-stack/scripts/...
  study-stack/references/...
  study-stack/assets/...

Pass --flat if a target importer expects SKILL.md directly at the ZIP root.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import zipfile

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SRC = REPO_ROOT / "dist" / "workbuddy" / "study-stack"
DEFAULT_OUT = REPO_ROOT / "dist" / "study-stack-workbuddy.zip"
FIXED_TIMESTAMP = (2026, 1, 1, 0, 0, 0)
SKIP_NAMES = {"__pycache__", ".DS_Store"}


def pack_workbuddy_zip(src_dir: Path, out_zip: Path, *, flat: bool = False) -> tuple[int, int]:
    entry_skill = src_dir / "SKILL.md"
    if not entry_skill.is_file():
        raise FileNotFoundError(
            f"Missing {entry_skill}. Fix: run `npm run build:harnesses` before packing WorkBuddy ZIP."
        )

    files: list[Path] = []
    for path in sorted(src_dir.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_NAMES for part in path.relative_to(src_dir).parts):
            continue
        if path.suffix in {".pyc", ".zip"}:
            continue
        files.append(path)

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    prefix = "" if flat else f"{src_dir.name}/"

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for file_path in files:
            rel = file_path.relative_to(src_dir).as_posix()
            arcname = f"{prefix}{rel}"
            info = zipfile.ZipInfo(filename=arcname, date_time=FIXED_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            # Preserve executable bit on scripts/*.py; standard 0644 on all other files
            mode = 0o755 if rel.startswith("scripts/") and rel.endswith(".py") else 0o644
            info.external_attr = (mode & 0xFFFF) << 16
            zf.writestr(info, file_path.read_bytes())

    return len(files), out_zip.stat().st_size


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pack dist/workbuddy/study-stack into a WorkBuddy skill ZIP.")
    parser.add_argument("--src", type=Path, default=DEFAULT_SRC, help="Source single-skill directory")
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUT, help="Output .zip path")
    parser.add_argument(
        "--flat",
        action="store_true",
        help="Place SKILL.md directly at ZIP root instead of inside a top-level study-stack/ folder",
    )
    args = parser.parse_args(argv)

    try:
        count, size_bytes = pack_workbuddy_zip(args.src.resolve(), args.output.resolve(), flat=args.flat)
    except FileNotFoundError as exc:
        print(f"BAD {exc}", file=sys.stderr)
        return 1

    layout = "flat root SKILL.md" if args.flat else f"{args.src.name}/SKILL.md"
    print(f"OK  packed {args.output} ({count} files, {size_bytes / 1024:.1f} KB, layout: {layout})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

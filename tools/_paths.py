"""Shared zero-dependency path resolution helpers for StudyStack scripts.

Works identically from both:
  - the canonical repo / multi-skill bundles (`tools/` + `templates/`), and
  - self-contained single-skill bundles such as WorkBuddy (`scripts/` + `assets/templates/`).
"""
from __future__ import annotations

from pathlib import Path


def resolve_bundle_root(script_file: str | Path) -> Path:
    """Return the parent directory that owns `tools/` or `scripts/`."""
    return Path(script_file).resolve().parent.parent


def resolve_templates_dir(script_file: str | Path) -> Path:
    """Resolve `templates/` (repo/plugin bundles) or `assets/templates/` (single-skill bundles)."""
    bundle_root = resolve_bundle_root(script_file)
    for candidate in (bundle_root / "templates", bundle_root / "assets" / "templates"):
        if candidate.exists():
            return candidate
    return bundle_root / "templates"


def script_dir_label(script_file: str | Path) -> str:
    """Return the active script directory name (`tools` or `scripts`) for Fix hints."""
    return Path(script_file).resolve().parent.name

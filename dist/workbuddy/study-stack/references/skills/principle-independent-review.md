# Principle: Independent Review

An author re-reading their own draft misses spoilers, unclear jumps, and clipped SVG labels.

## Rules

- Run deterministic validators (`<skill-dir>/scripts/build_lecture.py --check`, `<skill-dir>/scripts/check_vault.py`) first so human/reviewer attention focuses on pedagogy and clarity.
- For visual lessons and high-stakes grading, dispatch a separate read-only reviewer (`references/agents/study-reviewer.md`) with rendered screenshots (desktop light/dark + mobile) or raw image crops.
- Never silently downgrade review rigor; if independent review could not run, disclose the exact gap explicitly.

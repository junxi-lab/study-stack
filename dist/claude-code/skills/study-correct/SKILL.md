---
name: study-correct
description: Turn recurring AI tutoring errors into permanent schema, template, or linter checks (Trust Pyramid) and run periodic vault meditation to prune drift.
disable-model-invocation: true
---

# Structural Self-Correction & Vault Meditation

Inspired by `@poteto`'s `/correct` and `brainmaxxing`'s `/ruminate` + `/meditate`: stop pasting new bold warnings into prompt docs when an AI tutoring mistake repeats. Make the mistake mechanically impossible instead.

## 1. The Trust Pyramid Correction Loop (Whenever the Operator Corrects the AI)

Walk strictly from bottom (strongest) to top (weakest):

1. **Schema / Structure**: Can `study.config.json` or the ledger layout make the bad state unrepresentable?
2. **Deterministic Linter (Error Names the Fix)**: Can `tools/check_vault.py`, `tools/build_lecture.py`, `tools/check_svg.py`, or `tools/check_cards.py` catch it and print an exact `Fix:` instruction?
3. **Executable Regression Test**: Add a failing unit test in `tests/` reproducing the real past mistake, implement the validator rule, and prove the test passes.
4. **Template Fix**: Fix `templates/lecture-v4/` or `tools/init_vault.py` so future generations start clean.
5. **Prose Last**: Only edit `SKILL.md` wording when the invariant genuinely cannot be checked mechanically.

## 2. Periodic Vault Meditation (Weekly / Monthly)

1. Scan `<subject>/log.md` across the past 2–4 weeks for hidden cross-problem patterns:
   - Bottlenecks stuck at `1/5` for >14 days → missing prerequisite or boundary lab, not "needs more drill volume".
   - Repeated slips on one micro-skill → promote from slip to real weakness item.
2. Roll older graduated/merged rows from `weakness-ledger.md` into `weakness-archive.md` well before hitting `weakness_max_chars`.
3. Prune stale snapshots (`> snapshot_stale_days`) from `<subject>/profile.md` and remove finished todos.
4. Re-run `python3 <study-stack>/tools/check_vault.py` and refresh `python3 <study-stack>/tools/build_board.py`.

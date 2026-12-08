# Principle: Encode Lessons in Validators

Appending another bold warning to a 20-KB prompt file increases context load while remaining easy to ignore under pressure.

## The Trust Pyramid (Strongest to Weakest)

1. **Schema & Structure**: make invalid states unrepresentable (e.g., `study.config.json`, single-source `weakness-ledger.md`).
2. **Deterministic Linters & Build Scripts**: fail fast with error messages that name the exact fix (`<skill-dir>/scripts/check_vault.py`, `<skill-dir>/scripts/build_lecture.py`).
3. **Automated Tests**: prove every linter rule fails on a real past mistake (`tests/`).
4. **Natural-Language Prose**: add wording to `SKILL.md` only when a check cannot be expressed mechanically.

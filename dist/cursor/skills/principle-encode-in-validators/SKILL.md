---
name: principle-encode-in-validators
description: When an AI tutoring error repeats, push the fix down the Trust Pyramid—schema, templates, and deterministic scripts first, prose rules last.
disable-model-invocation: true
---

# Principle: Encode Lessons in Validators

Appending another bold warning to a 20-KB prompt file increases context load while remaining easy to ignore under pressure.

## The Trust Pyramid (Strongest to Weakest)

1. **Schema & Structure**: make invalid states unrepresentable (e.g., `study.config.json`, single-source `weakness-ledger.md`).
2. **Deterministic Linters & Build Scripts**: fail fast with error messages that name the exact fix (`tools/check_vault.py`, `tools/build_lecture.py`).
3. **Automated Tests**: prove every linter rule fails on a real past mistake (`tests/`).
4. **Natural-Language Prose**: add wording to `SKILL.md` only when a check cannot be expressed mechanically.

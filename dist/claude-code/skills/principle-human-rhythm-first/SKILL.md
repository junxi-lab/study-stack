---
name: principle-human-rhythm-first
description: Sleep cutoffs, daily time budgets, and rest days are hard constraints; unfinished practice rolls forward without debt stacking.
disable-model-invocation: true
---

# Principle: Human Rhythm First

Long-term retention depends on sleep consolidation and sustainable cadence—never on guilt-driven backlog debt.

## Rules

- Read `daily_budget_minutes`, `stop_time`, and `rest_weekdays` from `study.config.json`.
- Never schedule Active Focus Pool target dates on configured `rest_weekdays` (enforced by `tools/check_vault.py`).
- When a timed session stops at cutoff, grade only attempted work, mark remaining items *untested*, and never double the next day's load as catch-up debt.

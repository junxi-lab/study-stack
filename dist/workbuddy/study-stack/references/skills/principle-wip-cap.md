# Principle: Hard WIP Cap

Trying to fix 15 weaknesses in one week produces fatigue and zero graduations.

## Rules

- Active Focus Pool caps are hard invariants in `study.config.json` (default: `<=5` total, `<=2` per subject) and verified by `<skill-dir>/scripts/check_vault.py`.
- Only `unlocated` and `0/5`–`2/5` items occupy Focus Pool slots (`3/5` near-graduation items verify inside normal mixed practice).
- When receiving a new test with multiple misses, log all real breaks into the ledger, deliver concise written feedback for every missed problem so the learner can correct on the spot, and cap immediate **interactive HTML micro-lesson** delivery to the **single highest-leverage bottleneck** (`<= 1`). The WIP cap restricts active focus slots and interactive micro-lessons—never per-problem grading feedback.

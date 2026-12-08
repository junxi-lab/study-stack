# Playbook: Flash Drills & Weekly Half-Page Pocket Sheets

Use to generate fast, zero-overload retrieval practice (`1/5 -> 3/5` ice-breaking) without violating the flash-drill ban list or evening sleep budgets.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `SKILL.md` (especially `dual-track-graduation`, `no-spoiler-before-attempt`, `human-rhythm-first`).
2. Read `study.config.json` and inspect active `1/5`–`2/5` items in `weakness-ledger.md` via `<skill-dir>/scripts/read_vault.py`.
3. Filter strictly against the **Flash-Drill Ban List** (`references/skills/drill-and-verify.md`): allow only route-selection, geometric construction, circuit/apparatus recognition, or structural classification; exclude calculation/simplification, precision/units, root filtering, enumeration, lab observations, full proofs, and free writing grammar.
4. Execute `references/skills/drill-and-verify.md`: author 2–3 unhinted 90-second flash prompts (clean figures, zero model names in headers, explicit stop boundary such as *"draw auxiliary line and name the theorem only; skip arithmetic"*). For weekly pocket sheets, pair Zone A (<=5 min) with 1 screen-free, non-calculator Zone B item (<=10 min) and the 3-checkbox honesty header.
5. Run `<skill-dir>/scripts/check_svg.py` on any newly generated diagrams and review via `references/skills/review-material.md` (light layout + anti-spoiler check if reusing previously verified problems).
6. Deliver separate student PDF and teacher/self answer key, reminding that pocket sheets carry zero evening debt and cap at `3/5` (never `4/5` graduation).

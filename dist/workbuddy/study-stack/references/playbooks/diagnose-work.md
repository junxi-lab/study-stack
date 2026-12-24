# Playbook: Diagnose Completed Work & First-Break Triage

Use when receiving completed exercises, practice tests, essays, or photos of handwritten work.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `SKILL.md` (especially `verify-raw-evidence`, `diagnose-first-break`, `wip-cap`, `evidence-over-exposure`).
2. Read `study.config.json`, the active focus pool in `weakness-ledger.md`, and relevant entries in the subject ledger via `<skill-dir>/scripts/read_vault.py`.
3. Execute `references/skills/diagnose-work.md`: inspect raw submissions (high-resolution crops if photographed; independent mark tally without fudging totals) and locate the **first invalid step** along each problem's causal chain.
4. Exclude pre-instruction probes from grading and weakness creation. Return their observations to references/skills/micro-probe.md. Perform **3-way routing** only on eligible work:
   - **Memorization gap** (definitions, formulas + conditions, vocabulary, command words) -> deliver flashcards immediately.
   - **Verified Slip** (proven prior competence, single high-load arithmetic/copy slip) -> note in the session log; do not pollute the weakness ledger.
   - **Systemic misconception, route failure, or execution gap** -> merge into an existing parent weakness item (taking `min(level_A, level_B)`) or create one coarse-grained item (`unlocated` or `0/5`–`1/5`). Mark downstream blank or arithmetic-carried steps as *blocked/untested*.
5. Scan unhinted correct work for positive **FIRe higher-order credit** (explicit method shown, tricky boundary hit, separate day from prior pass) and update any passing items toward `3/5` or `4/5`.
6. Enforce the WIP cap (`focus_pool_max` total, `focus_per_subject_max` per subject, `unlocated`/`0/5`–`2/5` only, target dates never on `rest_weekdays`). Pick the **single highest-urgency bottleneck** from this submission; when a lesson entry is needed (still respecting flashcard-only memorization gaps, slips, blank micro-probes, and independently verified prior knowledge), deliver a targeted single-point lesson via `references/skills/micro-lesson.md` anchored on **the selected focus problem's actual diagram/prompt and every sub-break exposed on that problem**—never substitute an older problem's lesson under the same weakness ID as the primary entry for a newly missed paper or a repeat error (an older lesson may only be cited as a secondary reference clearly labeled as an earlier example).
7. Execute `references/skills/study-finish.md` to update records, run `<skill-dir>/scripts/check_vault.py` and `<skill-dir>/scripts/build_board.py`, and report delivered materials, pending items, and unverified mastery separately.

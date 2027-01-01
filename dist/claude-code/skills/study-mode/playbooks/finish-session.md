# Playbook: Finish Session & Mastery Reconciliation

Use at the end of a study session (or multi-subject round) to reconcile real evidence against the weakness ledger, validate the vault, and leave a crisp handoff.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `study-mode/SKILL.md` (especially `evidence-over-exposure`, `dual-track-graduation`, `wip-cap`, `encode-in-validators`).
2. Include the opted-in InkBrook learning receipt in the final handoff. Execute `skills/study-finish/SKILL.md`: audit every subject touched in this session for raw first-attempt evidence, hint level, corrections, flash-drill ice-breakers, and full-task or FIRe graduation evidence.
3. Update `weakness-ledger.md` using the frictionless 0–5 rubric (`unlocated`, `0/5`–`5/5`):
   - Enforce dual-track graduation: 90-second flash drills cap at `3/5`; `4/5` requires >=2 independent unhinted passes on distinct dates (>=2 days after last lesson) with at least 1 controlled full task or verified FIRe transfer.
   - Move `4/5` graduated items and merged duplicates to the closed section, preserving `#wNN` anchors.
   - Rebalance the Active Focus Pool within `focus_pool_max` and `focus_per_subject_max`, aligning due dates to non-rest days.
4. Append raw diagnostic and grading details to each touched subject's `log.md` (append-only; never rewrite prior history) and refresh concise snapshots in `profile.md` within `limits.snapshot_max_chars` (default `180`).
5. When planning is enabled, reconcile each anchor, delayed follow-up, and pending `track: "correction"` item per `skills/study-finish/SKILL.md`, including non-focus reviews and archived retention. Run the vault’s close wrapper or `python3 <study-stack>/tools/build_board.py --root . --finish`. Resolve validation errors, use the embedded card receipt and verify each ID exactly once on the plan and dashboard.
6. Present a concise session receipt separating: **verified mastery changes**, **delivered materials**, **pending corrections / unverified items**, and **next session's #1 focus action** (citing governing principles).

# Playbook: Weekly Hygiene & Meta-Reflection

Use once a week (or when the vault approaches length caps) to prevent ledger bloat, prune stale snapshots, surface hidden recurring misconceptions, and turn recurring AI mistakes into deterministic checks.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `study-mode/SKILL.md` (especially `encode-in-validators`, `human-rhythm-first`, `wip-cap`).
2. Run `python3 <study-stack>/tools/check_vault.py` to capture current hygiene status (length caps, overdue focus targets, stale snapshots, broken anchors).
3. For opted-in vaults compare the seven-day InkBrook report with actual independent errors using `python3 <study-stack>/tools/card_learning.py --root .`. Audit `weakness-ledger.md`:
   - Roll closed/merged rows exceeding archive thresholds into `weakness-archive.md` while keeping sequential IDs and `#wNN` anchors intact.
   - Identify neglected subjects or stuck `1/5` bottlenecks that stayed in the focus pool >14 days without breaking through; propose a prerequisite check or visual bridge rather than more drill volume.
4. Prune snapshots older than `snapshot_stale_days` from each subject's `profile.md` (raw history stays safe in `log.md`) and delete completed items from subject todo lists.
5. **Reflect & Harden**: scan recent logs for any recurring *AI tutoring* failure (spoiler leak, overly hard variant, vague phrasing, diagram flaw). Fix the root cause down the Trust Pyramid: schema/validator -> template -> skill wording last.
6. Re-run `python3 <study-stack>/tools/check_vault.py` until exit code `0`, then refresh the offline dashboard with `python3 <study-stack>/tools/build_board.py`.
7. Deliver a 1-page weekly brief (`plan vs. actual`, `verified graduations`, `bottlenecks needing human decision`, and `next week's focus pool`)—with zero speculation where logs are missing.

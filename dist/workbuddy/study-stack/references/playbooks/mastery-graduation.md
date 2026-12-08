# Playbook: Mastery Graduation (3/5 -> 4/5 Full-Task Verification)

Use when one or more items sit at `3/5` (one pass away from graduation) or when verifying a flash-banned skill under realistic full-task conditions.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `SKILL.md` (especially `evidence-over-exposure`, `dual-track-graduation`, `no-spoiler-before-attempt`).
2. Inspect `3/5` items and their prior pass dates/contexts in `weakness-ledger.md` and `<subject>/log.md` (`<skill-dir>/scripts/read_vault.py`). Confirm at least >=2 days have elapsed since the last lesson and verify the previous pass date is strictly earlier than today.
3. Build or select 1–2 **unhinted, fresh-context full problems** (changed diagram/numbers/framing, zero hints, no pre-drawn lines, blank/dot-grid space) via `references/skills/drill-and-verify.md` — or check whether an upcoming mixed practice set naturally tests the skill for FIRe higher-order credit.
4. After receiving raw learner output, grade via `references/skills/diagnose-work.md`:
   - Full explicit execution on the tricky boundary with zero hints -> promote to **`4/5`** and move the row to `## Closed or Merged` in `weakness-ledger.md` (keeping `#wNN` anchor).
   - Missed or bypassed via shortcut -> keep at `1/5`–`3/5`, identify the exact first break, and schedule targeted repair.
5. Run `<skill-dir>/scripts/check_vault.py` and refresh `<skill-dir>/scripts/build_board.py`.
6. Report newly graduated IDs with exact dates/links and schedule a light spiral check >=14 days out to verify `5/5` retention.

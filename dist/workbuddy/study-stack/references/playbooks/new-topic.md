# Playbook: New Topic (Probe Before Lecture)

Use for new instruction, resuming a chapter or a standalone probe. Never launch a 30-minute placement exam or lecture basics the learner already knows.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `SKILL.md` (especially `probe-before-lecture`, `no-spoiler-before-attempt`, `human-rhythm-first`).
2. Read `study.config.json` and the target subject's current `profile.md` (via `<skill-dir>/scripts/read_vault.py`) to confirm learner level, time budget, and whether an overlapping syllabus diff (`A/B/C`) applies.
3. For teaching, preparation or continuation, load references/skills/new-lesson.md now. Map the scope and resume from real evidence. Skip steps 4–5 only for blocks with actual completed responses. For an unanswered packet recover the pending question. For a partial probe continue at the missing evidence. For a probe-only request, use steps 4–5 without starting instruction.
4. Clear only unfamiliar vocabulary and symbols without disclosing the tested relationship. Use references/skills/micro-probe.md for a 3-minute probe of 3–5 building blocks, including a boundary case. Keep its scoring actions within the scope of step 5.
5. Collect actual responses before scoring. In live mode wait at the current prompt. For offline preparation separate unanswered probes from conditional teaching and teacher keys. Skip cleanly passed basics. Distinguish an unstudied topic from an evidenced weakness. Without responses, leave results pending. For probe-only work stop teaching here and proceed to checks.
6. For instruction follow the new-lesson stages through worked example, faded practice, closed-book reconstruction and delayed transfer. Pause at unanswered gates and schedule only what fits. Use references/skills/micro-lesson.md for an interactive single-point lesson when needed.
7. Run deterministic checks (`<skill-dir>/scripts/build_lecture.py --check` if HTML created, `<skill-dir>/scripts/check_vault.py` if vault edited) and dispatch independent read-only review (`references/agents/study-reviewer.md`) for newly authored diagrams or lessons (or explicitly report the exact review gap per `references/skills/review-material.md` if the host client cannot spawn read-only subagents).
8. Apply the new-lesson handoff for instruction or continuation. Summarize delivered items, skipped basics with rationale, and the next scheduled delayed transfer check (respecting configured `rest_weekdays`).

# Playbook: New Topic (Probe Before Lecture)

Use when entering an unfamiliar chapter, module, or skill area. Never launch a 30-minute placement exam or lecture basics the learner already knows.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `SKILL.md` (especially `probe-before-lecture`, `no-spoiler-before-attempt`, `human-rhythm-first`).
2. Read `study.config.json` and the target subject's current `profile.md` (via `<skill-dir>/scripts/read_vault.py`) to confirm learner level, time budget, and whether an overlapping syllabus diff (`A/B/C`) applies.
3. If the topic introduces unfamiliar vocabulary, symbols, or cross-language exam command words, deliver crisp definition flashcards first before probing—never test blind vocabulary.
4. Execute `references/skills/micro-probe.md`: break the topic into 3–5 atomic building blocks and build a **3-minute visual route-selection micro-probe** (clean figure/prompt, <=45 s per item, first step only + one boundary counterexample question).
5. Present the probe with zero hints and wait for the learner's response (or deliver printable/HTML probe in `companion` mode).
6. Score the probe by building block:
   - **Passed route + boundary premise cleanly**: log *"Prior route verified (mixed transfer pending)"* in the subject ledger; skip basic conceptual lectures and do not open a weakness item.
   - **Blocked, lucky guess without rationale, or missed boundary**: open a weakness item (`0/5` or `1/5`) and invoke `references/skills/micro-lesson.md` for the highest-leverage blocker only (5–10 min single-point interactive lesson).
7. Run deterministic checks (`<skill-dir>/scripts/build_lecture.py --check` if HTML created, `<skill-dir>/scripts/check_vault.py` if vault edited) and dispatch independent read-only review (`references/agents/study-reviewer.md`) for newly authored diagrams or lessons (or explicitly report the exact review gap per `references/skills/review-material.md` if the host client cannot spawn read-only subagents).
8. Summarize delivered items, skipped basics with rationale, and the next scheduled delayed transfer check (respecting configured `rest_weekdays`).

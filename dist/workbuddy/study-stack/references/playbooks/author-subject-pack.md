# Playbook: Author a Subject Pack (Open-Source Contribution)

Use when extending StudyStack to a new domain (e.g., AP Calculus, Organic Chemistry, Rust Systems, JLPT Japanese, Medical Anatomy) without breaking cross-harness packaging or deterministic validators.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `SKILL.md` (especially `encode-in-validators`, `probe-before-lecture`, `visual-before-algebra`).
2. Define the subject's **core failure modes**:
   - Which micro-skills qualify for 90-second first-break flash drills vs. belong on the flash-drill ban list?
   - What memorization items go straight to `memory-cards`?
   - What boundary counterexamples expose rote pattern-matching?
3. If the subject needs reusable diagrams (e.g., circuits, molecular graphs, memory layouts), extend `<skill-dir>/scripts/figlib.py` or add a domain helper that passes `<skill-dir>/scripts/check_svg.py` with zero raw `transform=`.
4. Author 1 complete, runnable example lesson (`.src.html` -> `<skill-dir>/scripts/build_lecture.py`) and 1 sample flashcard batch (`<skill-dir>/scripts/check_cards.py check`) proving zero spoilers and crisp visual clarity.
5. Add automated regression tests in `tests/` covering any new validator rule, run `npm run build:harnesses`, and verify `npm test` exits `0`.
6. Visually inspect rendered desktop (light & dark), mobile, and print PDF screenshots via `<skill-dir>/scripts/print_lecture.py --png` before opening a PR.

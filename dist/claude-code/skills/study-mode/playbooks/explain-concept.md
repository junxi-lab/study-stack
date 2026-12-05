# Playbook: Explain a Concept (Stuck Learner / Repeat Error)

Use when a learner says "I don't know how to start" or misses a previously explained concept again. Do not trap the learner in leading Socratic chains.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `study-mode/SKILL.md` (especially `anti-socratic-spoonfeeding`, `visual-before-algebra`, `no-spoiler-before-attempt`, `independent-review`).
2. Read `study.config.json` and check whether an existing verified lesson or weakness item already covers this exact bottleneck (`tools/read_vault.py`).
3. If the learner's attempt is completely blank and the break point is genuinely unknown, ask at most 1–2 neutral, non-leading diagnostic questions on a clean figure/prompt to locate the break; otherwise move immediately to step 4.
4. Execute `skills/micro-lesson/SKILL.md` to build one focused 5–10 minute single-point interactive HTML lesson (or reuse an existing verified section and add 1–2 fresh transfer items):
   - Clean Step-0 visual with **Predict-Before-Reveal Gate** (2–3 symmetric intuition options + misconception feedback).
   - **Visual Strip** or structural diagram exposing the invariant before formal algebra.
   - **Boundary-Breaking Micro-Lab** (or side-by-side `.compare` contrast) showing exactly when the rule works vs. breaks.
   - Optional 1-card **Faded Half-Step Transition**, followed by **1–2 unhinted fresh transfer items** with blank/dot-grid answer space and collapsible answers.
5. Assemble and lint the single-file lesson via `python3 <study-stack>/tools/build_lecture.py`.
6. Render desktop (1280px light & dark) and mobile (390px) screenshots and verify visual fidelity (plus independent read-only review via `agents/study-reviewer.md` before student handoff).
7. Schedule a delayed unhinted check (>=2 days later, not on `rest_weekdays`) in the weakness ledger, noting explicitly that same-day lesson completion counts at most as `2/5` (guided performance), never `4/5` mastery.

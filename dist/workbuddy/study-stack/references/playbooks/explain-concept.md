# Playbook: Explain a Concept (Stuck Learner / Repeat Error)

Use when a learner says "I don't know how to start" or misses a previously explained concept again. Do not trap the learner in leading Socratic chains.

Copy these steps verbatim into your active task list:

1. Review the inline Pedagogical Principles Index in `SKILL.md` (especially `anti-socratic-spoonfeeding`, `visual-before-algebra`, `no-spoiler-before-attempt`, `independent-review`).
2. Read `study.config.json` and inspect the relevant weakness item and any prior lessons (`<skill-dir>/scripts/read_vault.py`) so you know what was already taught and what still failed.
3. If the learner's attempt is completely blank and the break point is genuinely unknown, ask at most 1–2 neutral, non-leading diagnostic questions on a clean figure/prompt to locate the break; otherwise move immediately to step 4.
4. Execute `references/skills/micro-lesson.md` to build one focused 5–10 minute single-point interactive HTML lesson around the **selected focus problem's actual diagram/prompt and every sub-break exposed on that problem** (only reuse an existing verified section directly when there is **no new missed submission**, the old section covers **every** current sub-break, and the learner has **not** already received/seen it—treat any previously delivered lesson without an explicit unread record as already seen, and never hand back an earlier example as the primary entry for a repeat error or a new missed paper):
   - Clean Step-0 visual with **Predict-Before-Reveal Gate** (2–3 symmetric intuition options + misconception feedback).
   - **Visual Strip** or structural diagram exposing the invariant before formal algebra.
   - **Boundary-Breaking Micro-Lab** (or side-by-side `.compare` contrast) showing exactly when the rule works vs. breaks.
   - Optional 1-card **Faded Half-Step Transition**, followed by **1–2 unhinted fresh transfer items** with blank/dot-grid answer space and collapsible answers.
5. Assemble and lint the single-file lesson via `python3 <skill-dir>/scripts/build_lecture.py`.
6. Render desktop (1280px light & dark) and mobile (390px) screenshots and verify visual fidelity (plus independent read-only review via `references/agents/study-reviewer.md` before student handoff); if the host client lacks browser capture or read-only subagent tools, never claim checks passed—explicitly report the exact inspection gap per `references/skills/review-material.md`.
7. Schedule a delayed unhinted check (>=2 days later, not on `rest_weekdays`) in the weakness ledger, noting explicitly that same-day lesson completion counts at most as `2/5` (guided performance), never `4/5` mastery.

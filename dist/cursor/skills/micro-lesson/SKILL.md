---
name: micro-lesson
description: Author a single-point 5-10 minute offline interactive HTML micro-lesson with Step-0 prediction gate, visual strip, boundary-breaking lab, faded half-step, and unhinted transfer check.
disable-model-invocation: true
---

# Interactive Single-Point Micro-Lesson (Lecture Engine v4)

Fight the **fluency illusion**: one focused bottleneck per lesson, visual intuition before algebra, prediction before explanation, and unhinted transfer at the end.

## 1. Scope & Anti-Slop Discipline

- **One bottleneck only** (5–10 minutes reading + practice; fits inside the learner's daily time budget).
- **Strict lesson-reuse boundary (never substitute an old problem for a new miss or repeat error)**:
  - When reviewing a **newly submitted missed problem/worksheet**, or when the learner **repeats an error after already seeing an earlier lesson**, and a lesson entry is needed (still respecting flashcard-only memorization gaps, verified slips, blank-attempt micro-probes, and independently verified prior knowledge), author the new micro-lesson around **the selected focus problem's actual diagram/prompt and every sub-break exposed on that problem**. Do not point the learner to an older problem's lesson under the same weakness ID as the primary entry (at most link the old page as secondary background, explicitly labeled as an earlier example).
  - Directly reusing an existing verified lesson section (+ 1–2 fresh transfer variants) is permitted **only** for standalone concept prep (no new missed submission) when that section covers **every** exposed sub-break and the learner has **verified unread status** (any previously delivered lesson without an explicit unread record counts as already seen).
- Write in clear, target-level exam/working language—zero unexplained jargon, zero internal ledger IDs or tags leaked into student copy.
- Never replace this lesson with a chain of leading Socratic hints that spoon-feed the construction.

## 2. Required Pedagogical Architecture (`templates/lecture-v4/skeleton.html`)

Build a clean HTML source using `templates/lecture-v4/skeleton.html` and assemble a single offline file with `tools/build_lecture.py`:

1. **Hero & Summary Card**: state what the learner already got right (if diagnosing work), the single break point, and the exact action/time budget. **Never spoil the prediction answer in the hero card.**
2. **Section 01 — Step-0 Predict-Before-Reveal Gate (`.stepper[data-gate="predict"]`)**:
   - Show a **clean Step-0 figure** (no auxiliary lines, no answer annotations).
   - Provide 2–3 symmetric intuition options (`.predict-opt`) with targeted misconception feedback (`data-fb`) plus a `.predict-skip` link for fast review.
   - For standalone instruction or an unexplained problem, Step 0 asks the learner to predict the first move on the clean figure before unlocking Step 1. When the micro-lesson accompanies graded work whose concise worked steps were already delivered in grading feedback (`skills/diagnose-work/SKILL.md`), keep the Hero card free of the gate's answer and set `.predict-gate` to test the core misconception contrast or a condition-change prediction (e.g., switching series to parallel or contrasting two look-alike cues) so Step 0 remains an unspoiled thinking check.
   - Unlock Step 1..N step-by-step reveals (`[data-steps]` / `[data-dim]`) only after prediction or explicit skip.
   - **Hard guardrail**: `.predict-gate` belongs strictly in Section 01 teaching; never put prediction buttons or hints inside independent practice.
   - In every teaching section, after prediction and before using a new result, connect the visible pattern to the general rule. Explain where its terms come from and why each key operation helps. Keep that reasoning on the main learner path, even when an optional proof is collapsed. A formula banner, substitution check or unexplained arrow alone is insufficient.
3. **Visual Strip Before Algebra (`.visual-strip`)**: align proportional color bars or structural blocks so the invariant pops out visually before introducing equations.
4. **Section 02 — Boundary-Breaking Lab or Side-by-Side Contrast**:
   - When a rule has a strict applicability premise, embed an interactive `.lab.boundary-lab.has-print-pair` slider/toggle that flips between `Valid` and `Breaks` live—**and include `.lab-print-pair` static dual-state figures for printing**.
   - Pair with a `.compare` two-column card contrasting the trigger condition vs. the commonly confused trap.
5. **Section 03 — Faded Half-Step + 1–2 Unhinted Fresh Transfer Items**:
   - Optional 1 `.faded-card` (first half worked, final step left as a blank `.dot-pad`).
   - 1–2 `.q-card` transfer problems with changed numbers, diagram orientation, or context—never verbatim recall of the worked example.
   - Every student answer area uses pure white space or `.dot-pad` (zero `placeholder`, zero pre-filled text, zero pre-drawn auxiliary lines).
   - Only the faded step may show its own feedback in `<details class="ans">` inside `.faded-card`. Keep transfer solutions in a separate teacher key. Never embed them anywhere in student HTML, including hidden elements, attributes, comments or scripts.
6. **Takeaway End Card (`.end-card`)**: 2 crisp sentences to carry out the door + clear reminder that delayed unhinted transfer (2–3 days later) proves real mastery.

## 3. Build, Lint & Visual Verification (Mandatory)

1. Assemble and lint into a standalone single-file HTML:
   ```bash
   python3 <study-stack>/tools/build_lecture.py <lesson.src.html> -o <lesson.html>
   ```
   Fix all blocking errors (`placeholder` in practice inputs, `.predict-gate` inside `.quiz`, embedded transfer answers, missing `.lab-print-pair`, raw SVG `transform=`) until exit code is `0`.
2. Render and inspect real screenshots at desktop light (`1280px`), desktop dark (`1280px`), and mobile (`390px`), testing the Step-0 prediction gate, step reveals, boundary lab states, and faded feedback. Inspect the full source for transfer answers that structural lint cannot recognize. If the host client cannot capture screenshots, never certify visual correctness—explicitly report the gap and instruct the user to verify the HTML in a browser.
3. Submit the finished HTML and screenshots to `agents/study-reviewer.md` before student handoff (or report the exact review gap honestly if the host client cannot spawn an independent read-only subagent).

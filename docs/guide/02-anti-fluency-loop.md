# Chapter 2 — How Skills Work Together in a Real Study Week (`0–5` Rubric & 12 Principles)

Across 27 datasets and 1.3 million learning observations, Koedinger et al. (2023, *PNAS*) showed that learners need roughly 7 unhinted practice opportunities per micro-skill—flashier explanations cannot skip retrieval practice. Real 2×–3× study efficiency gains (Kestin et al., 2025, *Nature Scientific Reports*) come from three habits: **skipping basics you already know, fixing the first invalid step in your work, and requiring delayed unhinted passes before crossing a skill off.**

Here is how StudyStack's skills connect across the four moments of a typical study week.

---

## 1. Before a New Chapter Starts — 3-Minute Visual Probe (`micro-probe`)

Instead of waiting for a bad quiz score or running a slow 30-minute placement test:

1. `micro-probe` splits the upcoming topic into 3–5 foundational building blocks (clearing unfamiliar second-language vocabulary via `memory-cards` first so language gaps are never misread as math/science gaps).
2. Each item shows a clean figure and takes under 45 seconds without end-of-problem arithmetic, asking two things:
   - What is your first move or core equation?
   - Change one condition so this rule stops holding—what breaks?
3. Stop after the requested probe or its findings. Untaught content or an unanswered probe alone does not establish a weakness.
4. For instruction, `new-lesson` skips demonstrated knowledge, derives formulas and explains key moves from concrete cases before using them, models one example and fades support on another. Compare closed-book recall against the source. Resume with recall and unhinted transfer after sleep.

### Continue a lesson on another day

Start on Thursday with a short request.

> /study-mode Teach me moments from scratch. I have 20 minutes. Ask one question and wait for me.

Even if the syllabus covers levers, check whether the learner can explain why pushing a door near its handle helps. Teach the missing idea if needed. Preserve the first attempt, assistance and correction in the subject log. When authorized, register structured `@lesson` handoffs via `record_lesson.py` below the dated log anchor. The dashboard counts the study entry only.

On the next study day, ask for a plan.

> /study-mode I have 15 minutes. Check due reviews and resume where we stopped.

If the learner completed closed-book recall on Thursday and rests on Friday, Saturday is the earliest follow-up. Start with unaided recall, then mix problem types. The [planner](03-trust-pyramid.md) (`lesson_plan.py`) reconciles stable IDs across lessons, the active focus pool, and—when opted in—due InkBrook flashcards within the shared daily budget. It estimates 10 minutes for focus-only tasks and flags work that cannot fit before a deadline. At wrap-up, `build_board.py --finish` validates the vault and produces the plan and `board.html` in one pass. It runs on request and sends no notifications.

Older logs need no conversion. Without structured entries the tutor checks earlier attempts. A delivered worksheet alone leaves the first attempt pending.

---

## 2. When Homework or Quiz Photos Come Back — First-Break Triage (`diagnose-work`)

On handwritten homework or quiz photos, `diagnose-work` inspects original high-resolution crops, transcribes visible writing verbatim, and tallies visible red-ink deductions independently (never fudging numbers to match header totals, and marking unclear ink as `UNREADABLE`). It then walks down the reasoning chain to the **first invalid step** (marking downstream ripple steps as `blocked / untested`):

1. **Missing fact or condition** (formula premise, lab phrasing, command word) → `memory-cards` creates flashcards immediately;
2. **Isolated slip** (a proven skill with a one-off copy error on the final line) → logged in `log.md` only, no weakness ID;
3. **Concept or method gap** → merged into an existing parent item in `weakness-ledger.md` or opened as one coarse-grained item.

The **Active Focus Pool** at the top of `weakness-ledger.md` holds at most **5 items total (2 per subject)** (`unlocated` and `0/5–2/5` only), keeping evening interactive micro-lesson effort (`<= 1` per submission) locked onto the single highest-urgency bottleneck. Every missed or deducted sub-part still receives concise, self-contained written feedback on the spot so the learner knows where to start correcting, and substantive misses or blank items enter a parallel `track: "correction"` queue on the dashboard without replacing delayed independent verification. Meanwhile, unhinted correct multi-step problems are scanned for implicit review credit (FIRe) when the step is written explicitly, hits the boundary case, and occurs on a separate date.

---

## 3. When Stuck on a Concept — Single-Page Interactive Lesson (`micro-lesson` + `review-material`)

I learned the hard way why Socratic hint chains backfire: twenty mini-questions quietly pick the auxiliary line for me. Instead, `micro-lesson` builds one 5–10 minute standalone offline HTML file (`lecture-v4`):

1. **Step-0 Predict Gate (`.predict-gate`)**: Clean diagram + 2–3 intuition choices that address misconceptions before unlocking Step 1;
2. **Visual Strip (`.visual-strip`)**: Aligned proportional color bars exposing the structural relationship before algebra;
3. **Boundary-Breaking Lab (`.boundary-lab`)**: Live slider/toggle flipping between `Valid ✓` and `Breaks ✗` (paired with static `.lab-print-pair` figures for paper printing);
4. **Faded Step (`.faded-card`) + 1–2 Fresh Transfer Items (`.q-card`)**: Blank dot-grid pads with a separate transfer key.

Before handoff, `review-material` runs the deterministic linters, captures desktop light/dark and mobile screenshots, and dispatches the read-only `agents/study-reviewer.md` subagent.

---

## 4. Breaking the Ice & Graduating (`drill-and-verify` + `study-finish`)

Every weakness item is scored strictly from unhinted attempts:

| Score | Evidence Standard | Real-World Example | Status |
|---|---|---|---|
| `unlocated` | Blank response, process-less choice, or unreadable ink | Missed multiple-choice item with blank scratch space | Locate break first |
| `0/5` | Core concept, symbol, or object not recognized | Cannot identify which segment is inradius $r$ | Active focus |
| `1/5` | Unhinted first attempt fails, or fixed only by copying example | Corrected homework from key, stalled on a fresh variant | Active focus |
| `2/5` | Solved with hints, or solved **the same day** right after a lesson | Got transfer item #1 right five minutes after reading the lesson | Needs delayed check |
| `3/5` | **1 unhinted pass on a later day** (90s flash drill or full task) | Two days later, drew auxiliary radii and core equation in 90s unhinted | Leaves focus pool; 1 full check left |
| `4/5` | **>=2 unhinted passes across distinct days** (2nd >=2 days post-lesson), with **>=1 full task or verified FIRe transfer** | Passed Tuesday's 90s drill (`3/5`), solved Thursday's full problem cleanly → moves to `Closed or Merged` | **Graduated** |
| `5/5` | Clean unhinted pass **>=14 days after reaching `4/5`**, including boundary cases | Solved a twisted exam variant three weeks later on the first try | **Durable mastery** |

> **Dual-track guardrail**: 90-second first-step flash drills and 15-minute screen-free pocket sheets (`drill-and-verify`) cap strictly at `3/5`—**two 90-second drills never equal `4/5`**. Multi-step algebra, significant figures, enumeration tables, proof ordering, and free-writing grammar are banned from flash drills and always require complete written tasks.

---

## Appendix: The 12 Pedagogical Principles (`skills/principles/`)

Closing receipts cite these principle IDs so key tutoring choices remain auditable:

1. `principle-evidence-over-exposure` — Watching, nodding, or copying corrections is not mastery; only delayed unhinted transfer counts.
2. `principle-diagnose-first-break` — Locate the first invalid step on the causal chain; separate downstream blocked steps and isolated slips.
3. `principle-no-spoiler-before-attempt` — Predict before revealing in lessons; keep practice inputs blank or dot-grid with zero hints.
4. `principle-visual-before-algebra` — Expose structural or proportional relationships visually before formal algebra.
5. `principle-anti-socratic-spoonfeeding` — Deliver one clear single-point lesson on trigger cues instead of leading mini-question chains.
6. `principle-wip-cap` — Enforce Active Focus Pool caps (`<=5` total, `<=2` per subject); attack one bottleneck at a time.
7. `principle-dual-track-graduation` — 90s drills ice-break to `3/5`; `4/5` requires at least one full unhinted task or verified FIRe transfer.
8. `principle-probe-before-lecture` — Run a 3-minute route-selection probe before lecturing unfamiliar chapters.
9. `principle-human-rhythm-first` — Respect sleep cutoffs, rest days, and daily budgets; unfinished work rolls forward without debt stacking.
10. `principle-verify-raw-evidence` — Inspect original high-res photo crops and tally visible marks independently without guessing.
11. `principle-independent-review` — Separate authoring from read-only review and verify real rendered screenshots before delivery.
12. `principle-encode-in-validators` — Encode recurring AI mistakes into schema, templates, and Python linters before adding prose rules.

Next: [Chapter 3 — The Trust Pyramid & Local Script Reference](03-trust-pyramid.md)

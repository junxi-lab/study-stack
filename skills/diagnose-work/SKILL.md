---
name: diagnose-work
description: Inspect completed learner work or high-resolution exam photos without hallucination, locate the first invalid step, and execute 3-way routing.
disable-model-invocation: true
---

# Evidence-First Diagnosis & First-Break Triage

Diagnose from raw evidence—never from vague scores, assumptions, or OCR summaries.

## 1. Raw Visual & Score Verification (Mandatory for Photos/Scans)

When grading photographed or scanned handwritten work:

1. **Inspect high-resolution original crops** for every digit, sign (`+`/`-`), subscript, diagram mark, and crossed-out line. Never rely on full-page thumbnails or raw OCR alone.
2. **Transcribe verbatim before judging**: record `Question | Exact Visible Writing | Judgment | Evidence`, classifying each item as correct, wrong, incomplete, blank/no start, or notation/unit reminder (including full-credit items that warrant a brief writing note). Zoom in on unclear writing first; mark ink still illegible as `UNREADABLE (ask learner/parent)`—never guess and never count illegible ink as a student error.
3. **Tally visible teacher marks independently**: sum only clearly visible, non-duplicate deductions and compare against the header total. Report any discrepancy honestly—**never invent missing deductions to force totals to match**.
4. For high-stakes grading, dispatch an independent read-only visual check (`agents/study-reviewer.md`) with the exact image crops before finalizing permanent mastery changes (if the host client cannot spawn a read-only subagent, report the exact review gap explicitly instead of certifying independent review).

## 2. Locate the First Break (Causal Chain)

For each missed problem:

1. Rule out defects in the problem statement, diagram, or grading key first (author errors never become learner weaknesses).
2. Walk forward from the learner's last valid step to the **first invalid step (First Break)**.
3. Classify downstream steps on the same causal chain:
   - Left blank due to earlier blockage, or mechanically carrying an earlier wrong number with valid downstream method -> mark **`blocked / untested`** (do not open extra weakness IDs).
   - Independent misconception exposed after a minor slip, or when solving a later part using a given printed result -> triage normally.
4. For blank responses or notes like "no idea" / "didn't understand", **do not infer a specific formula-memory gap without evidence**—keep the ledger state honest (`unlocated` or prior evidence state) until verified.

## 3. Per-Problem Student Feedback & Tiered Correction Request

Deliver immediate, self-contained written feedback for **every missed or deducted sub-part** alongside grading (including the single problem chosen for an interactive micro-lesson):

1. **Every missed or deducted sub-part**: name the last valid step, cite the first invalid step or missing link and why it fails, and give the key continuation steps and final result needed to correct the problem. Keep isolated slips to one sentence. When one upstream error affects multiple sub-parts, state the scope of impact. Add brief notation or unit reminders on full-credit items when warranted.
2. **Blank or "no idea" items on graded work**: still provide an explicit entry point—which given condition to start from, why it applies, and the first move plus key steps. Keep solutions withheld only for unattempted independent retests, probes, or fresh practice sheets (`skills/principles/principle-no-spoiler-before-attempt/SKILL.md`).
3. **Tiered correction upload request**:
   - Explicitly list every substantive miss, blank item, and accompanying micro-lesson practice item that requires written red-pen correction and photo submission.
   - Exclude isolated slips and full-credit notation/unit reminders from the correction queue (handle with a concise note only).
4. **Separate first attempt, correction, and retest**: delivering feedback never counts as a completed correction or mastery pass. Wait until actual written corrections return before recording correction performance, and update mastery only from real evidence (delayed unhinted transfer on a fresh problem).
5. **Pre-send check**: cross-check every deducted sub-part against the student feedback before sending. Even without opening an interactive micro-lesson, can the learner tell which step to fix and why for every missed item? If any missed item contains only "no idea", `unlocated`, "next retest", or a bare final answer, complete its explanation before sending.

## 4. Execute 3-Way Routing

| Route | Trigger | Required Action |
|---|---|---|
| **1. Flashcard Now** | Missing factual recall, formula + applicability condition, vocabulary, or exam command word | Create atomic, self-contained flashcards in the learner's configured format immediately. |
| **2. Slip (Observe Only)** | Proven prior unhinted competence; isolated high-load copy/arithmetic slip | Log in `<subject>/log.md`; **do not create a weakness ID**. |
| **3. Systemic Weakness** | Concept gap, wrong model selection, boundary confusion, or repeatable execution bug | Merge into an existing parent item in `weakness-ledger.md` (set level to `min(level_A, level_B)`, preserve both source links), or open one coarse-grained item (`unlocated` / `0/5` / `1/5`). |

## 5. Focus Selection (`<= 1` Interactive Micro-Lesson) & Positive FIRe Scan

- Scan *correct*, unhinted problems in the same submission for **FIRe higher-order credit**: award 1 pass only when the learner (a) wrote the target step explicitly (no shortcut bypass), (b) hit the tricky boundary case, and (c) solved it on a separate day from any prior pass.
- Pick **at most 1 highest-urgency bottleneck** from this submission (weighing repeat errors, exam urgency, and learner load) for immediate **interactive HTML micro-lesson** delivery (`skills/micro-lesson/SKILL.md`), respecting `focus_pool_max` in `study.config.json`. This `<= 1` cap restricts interactive micro-lesson creation only—never omit concise per-problem feedback for all other missed items.

When a diagnosis changes the vault and planning is enabled, register both the delayed independent verification (`track` omitted / `"review"`) and each required written correction (`track: "correction"`, `event: "awaiting"`, stable `id`, optional `wid`) per `skills/study-finish/SKILL.md`. Keep unreturned work and pending corrections visible until verified or explicitly retired.

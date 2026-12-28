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
2. **Transcribe verbatim before judging**: record `Question | Exact Visible Writing | Judgment | Evidence`. Mark illegible ink as `UNREADABLE (ask learner/parent)`—never guess and never count illegible ink as a student error.
3. **Tally visible teacher marks independently**: sum only clearly visible, non-duplicate deductions and compare against the header total. Report any discrepancy honestly—**never invent missing deductions to force totals to match**.
4. For high-stakes grading, dispatch an independent read-only visual check (`agents/study-reviewer.md`) with the exact image crops before finalizing permanent mastery changes (if the host client cannot spawn a read-only subagent, report the exact review gap explicitly instead of certifying independent review).

## 2. Locate the First Break (Causal Chain)

For each missed problem:

1. Rule out defects in the problem statement, diagram, or grading key first (author errors never become learner weaknesses).
2. Walk forward from the learner's last valid step to the **first invalid step (First Break)**.
3. Classify downstream steps on the same causal chain:
   - Left blank due to earlier blockage, or mechanically carrying an earlier wrong number with valid downstream method -> mark **`blocked / untested`** (do not open extra weakness IDs).
   - Independent misconception exposed after a minor slip, or when solving a later part using a given printed result -> triage normally.

## 3. Execute 3-Way Routing

| Route | Trigger | Required Action |
|---|---|---|
| **1. Flashcard Now** | Missing factual recall, formula + applicability condition, vocabulary, or exam command word | Create atomic, self-contained flashcards in the learner's configured format immediately. |
| **2. Slip (Observe Only)** | Proven prior unhinted competence; isolated high-load copy/arithmetic slip | Log in `<subject>/log.md`; **do not create a weakness ID**. |
| **3. Systemic Weakness** | Concept gap, wrong model selection, boundary confusion, or repeatable execution bug | Merge into an existing parent item in `weakness-ledger.md` (set level to `min(level_A, level_B)`, preserve both source links), or open one coarse-grained item (`unlocated` / `0/5` / `1/5`). |

## 4. Focus Selection & Positive FIRe Scan

- Scan *correct*, unhinted problems in the same submission for **FIRe higher-order credit**: award 1 pass only when the learner (a) wrote the target step explicitly (no shortcut bypass), (b) hit the tricky boundary case, and (c) solved it on a separate day from any prior pass.
- Pick **at most 1 highest-urgency bottleneck** from this submission for immediate micro-lesson delivery (`skills/micro-lesson/SKILL.md`), respecting `focus_pool_max` in `study.config.json`.

When a diagnosis changes the vault and planning is enabled, register each follow-up per skills/study-finish/SKILL.md, including a fresh independent check after supported corrections. Keep unreturned work visible until evidence arrives.

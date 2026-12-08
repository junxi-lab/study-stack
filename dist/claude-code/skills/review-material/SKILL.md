---
name: review-material
description: Run deterministic validators, render visual screenshots, and dispatch an independent read-only review before delivering student-facing materials.
disable-model-invocation: true
---

# Independent Material & Visual Review

Never ship newly authored lessons, diagrams, flashcards, or worksheets on self-inspection alone—and never skip task-completeness review on a newly missed submission or repeat-error review by claiming to "reuse an existing lesson".

## 1. Run Deterministic Checks First (Zero Human/Reviewer Waste)

Before calling a reviewer, make every applicable validator pass with exit code `0`:
- Interactive HTML lesson: `python3 <study-stack>/tools/build_lecture.py --check [--source-date YYYY-MM-DD] <lesson.html>` (pass `--source-date` for missed-work lessons to block stale lesson reuse)
- Inline or standalone SVGs: `python3 <study-stack>/tools/check_svg.py <lesson.html>`
- Flashcards: `python3 <study-stack>/tools/check_cards.py check <cards.md>`
- Vault records: `python3 <study-stack>/tools/check_vault.py --root <vault-root>`

## 2. Capture Real Visual Evidence (Required Whenever Browser / Render Tools Exist)

- **Interactive HTML**: capture desktop light (`1280px`), desktop dark (`1280px`), mobile (`390px`), Step-0 locked state, unlocked derivation step, and broken boundary-lab state.
- **Printable PDFs**: run `tools/print_lecture.py --png <dir>` (or `pdftoppm`) and inspect every output page for clipping, orphan headings, blank pages, and `.lab-print-pair` rendering.
- **Environment fallback (no silent pass)**: if the host client (e.g., WorkBuddy) has no headless browser/screenshot tool available, never claim visual checks passed—explicitly report `Visual screenshot check: NOT RUN (host lacks browser capture)` in the delivery receipt and ask the user to open the HTML locally to inspect light/dark/mobile layouts.

## 3. Dispatch Independent Read-Only Reviewer

Invoke a separate read-only subagent using `agents/study-reviewer.md` and pass:
1. Original request + learner profile summary from `study.config.json`.
2. **Source problem & sub-break list** (for missed-work or repeat-error lessons: the exact current problem/diagram crop and every sub-break exposed on the selected focus problem).
3. Exact artifact paths and rendered screenshot paths (or raw image crops for grading review).
4. Expected deliverable checklist so the reviewer scores **Artifact Verdict** (`SHIP` / `REVISE` / `REWRITE`) and **Task Completeness** (`COMPLETE` / `INCOMPLETE`) separately.

## 4. Handle Findings Honestly

- Fix all blocking findings and re-check modified areas.
- Never silently downgrade review rigor; if browser screenshot capture or independent read-only subagent review could not run due to host environment limits, report the exact inspection gap explicitly in the delivery receipt and ask the user to inspect locally or run a fresh review session.

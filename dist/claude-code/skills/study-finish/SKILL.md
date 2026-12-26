---
name: study-finish
description: Reconcile real learner attempts against the 0-5 weakness ledger, enforce dual-track mastery graduation and WIP caps, run deterministic vault checks, and write a clean session receipt.
disable-model-invocation: true
---

# Session Finish & Mastery Reconciliation

Close every study session on verified evidence, clean single-source records, and green automated checks.

When `flashcards.learning.enabled` is true, refresh `python3 <study-stack>/tools/card_learning.py --root . --finish` at close. Report each relevant subject's today and seven-day review and forgot counts separately, current due load, cross-day signals and sync gaps. Include a fresh independent check only when the topic also warrants one. Never copy card IDs, raw reviews or answers into the ledger. Do not log a second attempt for a review or count it toward graduation. If unavailable, continue the local close and mark cloud evidence unknown.

## 1. Frictionless 0–5 Mastery Rubric

Use only these 7 exact states in `weakness-ledger.md` (no fuzzy qualifiers like "around 2/5" or "pending review"; Chinese vaults may use `待定位` for `unlocated`, `主攻1..N` for `Focus 1..N`, and `并入 #NN` for `merged -> #NN`):

| Level | Evidence Standard |
|---|---|
| `unlocated` | Blank response, process-less multiple choice, or illegible ink; next step is 1–2 neutral diagnostic prompts on a clean figure. |
| `0/5` | Confirmed unable to identify the core concept, symbol, or domain object. |
| `1/5` | Recognizes the concept, but first unhinted attempt fails or only corrected verbatim after seeing an example. |
| `2/5` | Completed with guidance/hints, immediately after a lesson, or correct answer with unreported hint conditions. |
| `3/5` | **1 verified unhinted independent pass** on a fresh variant, compliant 90-second first-break flash drill, or verified FIRe transfer. One controlled full-task pass away from graduation. |
| `4/5` | **Graduated**: >=2 unhinted independent passes on distinct dates (2nd pass >=2 days after last lesson with fresh context), **with at least 1 controlled full task or verified FIRe transfer** (never `flash + flash = 4/5`). Move to Closed/Merged table immediately (keep `#wNN` anchor). |
| `5/5` | Retained cleanly on delayed spiral review >=14 days after reaching `4/5`, with clear rationale and boundary counterexample handling. |

## 2. Dual-Track & Flash-Drill Guardrails

- 90-second first-break flash drills apply **only** to route-selection, diagram construction, circuit/apparatus recognition, or structural classification—and cap at `3/5`.
- Never put multi-step arithmetic/algebra simplification, precision/unit calculations, root filtering, enumeration tables, full lab observations, complete proof chains, or free writing grammar into 90-second flash drills; test them via complete tasks.

## 3. Single-Source Record Updates

For a new lesson, resume or delayed check, use the block handoff in skills/new-lesson/SKILL.md in the same subject log. Do not duplicate a recorded event. Probe results and coverage tags never assign grades. Diagnose only confirmed post-instruction independent failures for possible weakness changes. Keep ongoing lesson events distinct from mastery ratings.

1. **Raw Evidence -> `<subject>/log.md`**: prepend dated entries (`- YYYY-MM-DD: ...`); never rewrite historical lines (append explicit correction notes if fixing an earlier misread).
2. **Current Snapshot -> `<subject>/profile.md`**: keep concise pointers (`<= limits.snapshot_max_chars`, default `180` in `study.config.json`) to `log.md` / `ledger.md`, pruning snapshots older than `snapshot_stale_days`.
3. **Active State & Focus Pool -> `weakness-ledger.md`**:
   - Keep each row `<=` configured `weakness_row_max_chars` and total file `<=` `weakness_max_chars` (roll older closed items into `weakness-archive.md` when approaching cap).
   - Active Focus Pool holds **only** `unlocated` and `0/5`–`2/5` items (`3/5` near-graduation items verify inside regular mixed practice without occupying focus slots).
   - Enforce `focus_pool_max` total, `focus_per_subject_max` per subject, valid non-overdue target dates, and **zero target dates on configured `rest_weekdays`**.

## 4. Mandatory Deterministic Check & Dashboard Refresh

```bash
python3 <study-stack>/tools/check_vault.py --root <vault-root>
python3 <study-stack>/tools/build_board.py --root <vault-root>
```

Resolve every violation until `check_vault.py` exits `0`, then refresh the offline dashboard (`board.html`) from single-source vault files. Never claim completion while `check_vault.py` fails.

## 5. Closing Receipt

Report four items separately without conflating them:
1. **Verified Mastery Changes** (ID, old -> new level, exact evidence).
2. **Delivered Materials** (paths, review status, and for every primary lesson: **exact source problem/diagram anchored + sub-breaks covered**; if an existing section was reused under the standalone concept-prep exception, explicitly state the 3-condition check: `no new missed submission / full sub-break coverage / verified unread`).
3. **Pending / Unverified Items** (what still awaits learner attempts or delayed transfer).
4. **Next Session's #1 Action** + governing pedagogical principles cited.

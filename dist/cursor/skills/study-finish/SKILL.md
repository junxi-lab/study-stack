---
name: study-finish
description: Reconcile real learner attempts against the 0-5 weakness ledger, enforce dual-track mastery graduation and WIP caps, run deterministic vault checks, and write a clean session receipt.
disable-model-invocation: true
---

# Session Finish & Mastery Reconciliation

Close every study session on verified evidence, clean single-source records, and green automated checks.

When `flashcards.learning.enabled` is true, use the embedded `card_learning` receipt from the close command below. Do not query a second time. Report each relevant subject's today and seven-day review and forgot counts separately, current due load, cross-day signals and sync gaps. Include a fresh independent check only when the topic also warrants one. Never copy card IDs, raw reviews or answers into the ledger. Do not log a second attempt for a review or count it toward graduation. If unavailable, continue the local close and mark cloud evidence unknown.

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

Use the observation handoff in skills/new-lesson/SKILL.md for lessons and the following rules for **all** work when `planning` is enabled. A scheduled date, a packet and a guided answer never establish mastery.

- Give each dated log entry a unique anchor. For each distinct follow-up, keep one stable ledger `wid` (including non-focus and archived items) or a stable subject-local `id` for work without a weakness. Multiple targets can share one exercise. Give them the same `exercise` slug and due date to keep the set together. Allocate only incremental minutes to each target. Keep the focus date and explicit next-check date in agreement.
- Send a JSON array to `python3 <study-stack>/tools/record_lesson.py --root . --subject <slug> --date YYYY-MM-DD` on stdin. Preview first. Add `--apply` to register authorized changes. Point `evidence` to a same-day anchor. Repeated identical rows are safe. For a changed decision on the same day increment `revision`. A later observation supersedes the prior decision.
- For example, `{"wid":7,"block":"Check units on a fresh graph","event":"review","action":"full-check","due":"2026-12-29","minutes":8,"evidence":"#graph26"}` follows a Dec 26 observation. Use `fresh-attempt` for an independent retry, `full-check` for complete verification or `spaced-check` for retention at least 14 days after 4/5. Give an actual future date for each review.
- Use `awaiting` for an issued exercise with no response, `mixed` for an undated next mixed set, or `record-only` with a reason for a note that leaves any pending work intact. Use `done` with `result` set to `verified` only after actually verifying the response. Use `retired` with a reason for a deliberate withdrawal. Reconcile focus and dated ledger obligations before closing. Keep mastery decisions separate.
- **Parallel correction tracking (`track: "correction"`)**: use `track: "correction"` with a stable `id` and optional singular `wid` to track required written corrections or micro-lesson practice alongside (never instead of) a weakness's delayed independent review. Allowed events on `track: "correction"` are strictly `awaiting`, `done` (requires `result: "verified"` after inspecting written work), and `retired` (requires `reason`); `due` is forbidden on `done`/`retired`, and `action`/`exercise`/`deadline`/`record-only` are forbidden.
  - Open awaiting correction alongside a delayed `review`: `{"wid":7,"id":"quiz-q5","track":"correction","event":"awaiting","block":"Submit written correction for Q5","minutes":5,"evidence":"#graph26"}`.
  - Close after inspecting written correction on the **same day** (increment `revision` to `2`; on a later observation date, omit `revision` or keep `1`): `{"wid":7,"id":"quiz-q5","track":"correction","event":"done","result":"verified","revision":2,"block":"Q5 written correction verified","evidence":"#graph26fix"}`. Closing a correction never raises mastery past `2/5` and never closes the delayed `review`.
  - Verbal report without photo: if a photo is still expected, add a mastery-track `record-only` note so the correction stays open; if the parent confirms local verification and waives upload (or a fresh retest supersedes it), close with `{"wid":7,"id":"quiz-q5","track":"correction","event":"retired","reason":"Parent verified locally; keep delayed retest","block":"Q5 correction","evidence":"#graph26fix"}` (add `"revision":2` if retired the same day). Never mark `done` with `result: "verified"` without inspecting written work.

1. **Raw Evidence -> `<subject>/log.md`**: prepend dated entries (`- YYYY-MM-DD: ...`); never rewrite historical lines (append explicit correction notes if fixing an earlier misread).
2. **Current Snapshot -> `<subject>/profile.md`**: keep concise pointers (`<= limits.snapshot_max_chars`, default `180` in `study.config.json`) to `log.md` / `ledger.md`, pruning snapshots older than `snapshot_stale_days`.
3. **Active State & Focus Pool -> `weakness-ledger.md`**:
   - Keep each row `<=` configured `weakness_row_max_chars` and total file `<=` `weakness_max_chars` (roll older closed items into `weakness-archive.md` when approaching cap).
   - Active Focus Pool holds **only** `unlocated` and `0/5`–`2/5` items (`3/5` near-graduation items verify inside regular mixed practice without occupying focus slots).
   - Enforce `focus_pool_max` total, `focus_per_subject_max` per subject, valid non-overdue target dates, and **zero target dates on configured `rest_weekdays`**.

## 4. Mandatory Deterministic Check & Dashboard Refresh

```bash
python3 <study-stack>/tools/build_board.py --root <vault-root> --finish
```

The close command runs the validator and uses zero remaining minutes unless `--minutes N` is supplied. Use a vault-specific wrapper when configured. Reconcile every open ID exactly once across today, pending and blocked. Report overdue carry-overs, next seven days, later dates, missing responses, mixed practice and conflicts. Resolve every violation until `check_vault.py` exits `0`, then refresh the offline dashboard (`board.html`) from single-source vault files. Never claim completion while `check_vault.py` fails.

## 5. Closing Receipt

Report four items separately without conflating them:
1. **Verified Mastery Changes** (ID, old -> new level, exact evidence).
2. **Delivered Materials** (paths, review status, and for every primary lesson: **exact source problem/diagram anchored + sub-breaks covered**; if an existing section was reused under the standalone concept-prep exception, explicitly state the 3-condition check: `no new missed submission / full sub-break coverage / verified unread`).
3. **Pending / Unverified Items** (what still awaits learner attempts, open written corrections in `track: "correction"`, or delayed transfer).
4. **Next Session's #1 Action** + governing pedagogical principles cited.

---
name: study-stack
description: Use for structured AI-assisted learning workflows (学习模式/自学/伴学) including daily planning (今天学什么、安排复测), teaching or resuming a new chapter (学新课、从零教、继续新课) or running a 3-minute probe (新章探底), diagnosing completed work or homework photos for the first break (批改作业/错题分析), generating single-point interactive micro-lessons (单点互动讲义), flashcards and MCP learning analysis, audits and imports (记忆卡学情、查重、导入), closing a study session with 0-5 mastery updates (学习收尾/刷新看板), or weekly vault hygiene. Steps aside automatically for quick factual questions.
---

# Study Mode (Central Learning Router)

Generation is no longer the bottleneck in AI tutoring—**verifying real mastery** is. Reading a smooth explanation creates an *illusion of fluency*; only unhinted, delayed transfer proves competence.

`study-stack` is the single always-loaded entry point for StudyStack. Keep leaf skills and playbooks out of context until a branch fires.

## 0. Casual Question Escape Hatch

If the user only asks a quick factual lookup, translation, or isolated clarification without starting a learning loop, answer plainly and step aside. Do not force playbook ceremony onto trivial questions.

## 1. Bootstrapping a Learning Task

For card inventory, reconciliation, import or operation status, go directly to `references/playbooks/card-management.md`. No study vault is required.

When a real learning task begins:

1. **Locate state without context bloat.** Check whether `study.config.json` exists in the workspace root.
   - Missing? Invoke `references/skills/setup-study.md` first.
   - Present? Read `study.config.json`. Expand a leading `~` in a configured engine path before joining paths. Inspect only the active focus pool and relevant subject using `python3 <skill-dir>/scripts/read_vault.py <file>` (no flags for outline, `--section <heading>` or `--item <id>` for details). Never dump full history logs into context.
   - For a daily learning review with `flashcards.learning.enabled`, run `python3 <skill-dir>/scripts/card_learning.py --root .` once. Optionally filter by `--subject SLUG`. Compare seven-day and today counts with first attempts, hints and the focus pool. Use the card-management playbook for interpreting review signals. For analysis alone report findings and stop.
   - For daily planning, continuation and due reviews run `python3 <skill-dir>/scripts/lesson_plan.py --root .` from the vault first. Pass `--minutes N` for the remaining time after other commitments and the sleep cutoff. Use `--as-of YYYY-MM-DD` for a requested planning date. A rest day or exhausted budget means no new work. Do not add deferred items back. Resolve blocked items explicitly. Reconcile identical tasks with existing local schedules once by weakness ID or evidence. Use the latest observation for the lesson date and flag conflicting older commitments. Dates are proposals. Focus-only tasks default to 10 minutes. Check the estimate against the actual task. Do not print private evidence to the learner.
   - Use the plan's embedded `card_learning` receipt. Count each proposed `review-due-cards` block once against the shared budget. Review in InkBrook within that time, leaving scheduling to the app. Surface sync warnings, missing subjects or unavailable data. Do not add extra card blocks for a group-only report.
   - For a plan alone, report today's actions and times, later items and conflicts, then stop without writing or teaching. For a requested session, route the selected action below. Use the source line to resume. Never replace an explicit topic with a different due item.
2. **Match exactly one playbook** from the routing table below and read it completely. Resolve playbook paths relative to this entry file and leaf paths relative to the engine or bundle root.
3. **Copy the playbook's numbered steps verbatim into your active task/todo list** before authoring materials or updating records.
   - Step 1 of every run is reviewing the inline **Pedagogical Principles Index** below.
   - Any omitted step must remain visible in the task list as `skip: <specific reason>`—never drop a step silently.
4. **Close with deterministic checks and principle citations.** When planning is enabled, every dated log update needs the matching @lesson handoff in references/skills/study-finish.md, including returned work, corrections and unreturned assignments. Before declaring done, run `python3 <skill-dir>/scripts/check_vault.py` (when vault files changed) and `python3 <skill-dir>/scripts/build_lecture.py --check` (when HTML lessons changed). In your closing summary, separate **delivered**, **pending**, and **unverified mastery**, and cite the principles that governed key choices.

## 2. Playbook Routing Table

| Trigger Branch | Playbook | Core Leaf Skills |
|---|---|---|
| Checking or importing flashcards via MCP | `references/playbooks/card-management.md` | `memory-cards` |
| Teaching or resuming a new lesson, chapter or course, or giving or scoring a pre-instruction probe | `references/playbooks/new-topic.md` | `new-lesson`, `micro-probe`, `memory-cards`, `micro-lesson` |
| Reviewing completed exercises, exam photos, or errors except initial probes | `references/playbooks/diagnose-work.md` | `diagnose-work`, `memory-cards`, `micro-lesson`, `study-finish` |
| Learner says "I'm stuck" or repeats a known misconception | `references/playbooks/explain-concept.md` | `micro-lesson`, `review-material` |
| Authoring 90s flash drills or weekly half-page pocket sheets | `references/playbooks/flash-and-pocket.md` | `drill-and-verify`, `review-material` |
| Verifying `3/5` items for `4/5` full-task mastery graduation | `references/playbooks/mastery-graduation.md` | `drill-and-verify`, `diagnose-work`, `study-finish` |
| Ending a study session, updating mastery levels, or refreshing board | `references/playbooks/finish-session.md` | `study-finish` |
| Weekly review, pruning stale snapshots, hardening AI guardrails | `references/playbooks/weekly-hygiene.md` | `study-finish`, `study-correct` |
| Contributing a new subject pack or domain diagram helper | `references/playbooks/author-subject-pack.md` | `micro-lesson`, `memory-cards`, `review-material` |
| First-time workspace setup or changing learner profile/schedule | *(Direct skill)* | `setup-study` |

## 3. Inline Pedagogical Principles Index

Load the full `references/skills/<name>.md` file whenever a decision hits a hard edge case.

1. **`principle-evidence-over-exposure`** — Watching, nodding, or copying corrections is not mastery; only unhinted, delayed transfer counts.
2. **`principle-diagnose-first-break`** — Trace the causal chain to the *first* invalid step; isolate blocked downstream steps and proven slips.
3. **`principle-no-spoiler-before-attempt`** — Predict before revealing in lessons; keep independent practice inputs blank or dot-grid with zero hints or placeholders.
4. **`principle-visual-before-algebra`** — Expose geometric, structural, or proportional invariants visually before formal symbol manipulation.
5. **`principle-anti-socratic-spoonfeeding`** — Do not drag a stuck learner through leading mini-questions that reveal the key construction; deliver one crisp single-point lesson instead.
6. **`principle-wip-cap`** — Cap the active focus pool (`focus_pool_max` total, `focus_per_subject_max` per subject); attack one bottleneck at a time.
7. **`principle-dual-track-graduation`** — 90-second first-break flash drills can ice-break `1/5 -> 3/5`, but `4/5` graduation requires at least one full unhinted task or verified higher-order transfer.
8. **`principle-probe-before-lecture`** — Run a 3-minute visual route-selection micro-probe (with boundary counterexamples) before lecturing an unfamiliar topic.
9. **`principle-human-rhythm-first`** — Respect configured rest days, daily time budgets, and sleep cutoffs; unfinished work rolls forward without debt stacking.
10. **`principle-verify-raw-evidence`** — Read original high-resolution crops on photographed work; tally visible marks independently without fudging totals.
11. **`principle-independent-review`** — Separate material authoring from read-only review; inspect actual rendered screenshots before shipping visual lessons.
12. **`principle-encode-in-validators`** — When an AI tutoring mistake recurs, fix it in schema, templates, or deterministic scripts before adding more prose rules.

## 4. Explicit Leaf Skill Paths

All leaf skills, playbooks, principles, and the reviewer prompt are bundled under `references/` so only this single skill loads into context. Load them on demand via explicit relative paths from `<skill-dir>`:
- `references/skills/setup-study.md`
- `references/skills/new-lesson.md`
- `references/skills/micro-probe.md`
- `references/skills/diagnose-work.md`
- `references/skills/micro-lesson.md`
- `references/skills/drill-and-verify.md`
- `references/skills/memory-cards.md`
- `references/skills/review-material.md`
- `references/skills/study-finish.md`
- `references/skills/study-correct.md`
- Independent reviewer template: `references/agents/study-reviewer.md`

## 5. WorkBuddy Single-Skill Runtime Notes

- `<skill-dir>` is the folder containing this `SKILL.md` (`scripts/`, `references/`, and `assets/` are bundled inside it—no separate `study-stack` repo clone is needed).
- Run local validators and board scripts via `python3 <skill-dir>/scripts/<script>.py ...` (zero third-party packages; `<skill-dir>/scripts/build_lecture.py` and `<skill-dir>/scripts/init_vault.py` auto-resolve `<skill-dir>/assets/templates/`).
- For `references/agents/study-reviewer.md` and visual screenshot verification: if your WorkBuddy environment supports spawning an independent read-only subagent and browser screenshots, run both before handoff; if either capability is unavailable, never pretend verification passed—explicitly report the inspection gap in your closing receipt and ask the user to inspect the rendered HTML in a browser or run a fresh review session.

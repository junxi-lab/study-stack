# StudyStack `v0.3.2`

**Open-source agent skills to help students and self-learners study effectively with LLMs (for Claude Code, Cursor, Codex, Antigravity, and Tencent WorkBuddy).**

[中文说明 (README.zh-CN.md)](README.zh-CN.md) · [Human Guide (3 Chapters)](docs/guide/README.md) · [中文使用指南](docs/guide/README.zh-CN.md) · [Try Interactive Lesson Demo](examples/demo-lecture-right-triangle-circles.html) · [Try Dashboard Demo](examples/self-learner-vault/board.html) · [Changelog](CHANGELOG.md)

**v0.3.2** fixes two gaps in homework grading: every missed sub-part now gets a clear, self-contained explanation on the spot (including a starting move for blank answers without guessing an unproven formula gap), while interactive micro-lessons stay capped at 1 per submission. Substantive misses, blank items, and lesson practice also enter a parallel "Awaiting corrections" dashboard queue (`track: "correction"`) that never replaces delayed independent review. Existing vaults and logs keep working as-is. [Changelog](CHANGELOG.md) · [Grading & review workflow](docs/guide/02-anti-fluency-loop.md)

---

## Why I Built StudyStack

Hi, I'm **Junxi**—a 14-year-old middle school student juggling multiple local and international subjects every day.

Over the past few months, I've been using LLMs to study every night. At first, I assumed having a frontier model explain anything I missed would instantly speed up my learning. Instead, I ran straight into the exact walls almost every student hits with AI:

1. **Nodding along, then freezing on test day (the fluency illusion).** LLM explanations read so smoothly that I felt like I understood everything—until I closed the screen and tried a fresh problem two days later. When I looked up the learning-science papers, I found this trap has been measured repeatedly: smooth explanations inflate confidence while hurting delayed recall (Deslauriers et al., 2019, *PNAS*), and in a ~1,000-student high-school RCT, students who practiced with unconstrained GPT-4 scored **17% lower** once AI was removed than students who never used AI at all (Bastani et al., 2025, *PNAS*).
2. **"Socratic hinting" quietly stole the hardest step from me.** Early on, I installed a Socratic tutor prompt so the AI wouldn't just hand me answers—and ended up deleting it. When I got stuck on geometry and the AI asked, *"What happens if you connect center O to tangent point D?"*, it felt interactive, yet the AI had just done the hardest part of the problem for me: choosing the auxiliary line from a blank diagram.
3. **Homework-photo hallucinations and a pile of 40+ "weaknesses."** Dropping raw homework photos into chat led to misread minus signs, made-up point deductions fudged to match header totals, and long lectures over every downstream ripple of one early slip. Within days, I had nearly forty "weaknesses" piled up—completely overwhelming.
4. **Re-teaching basics I already knew, broken diagrams, and spoiler inputs.** New chapters burned 25 minutes explaining concepts I already understood, hand-coded AI SVGs had overlapping labels, and generated practice boxes leaked hints inside `placeholder` attributes.
5. **Mistaking same-night fixes for real mastery.** Solving a near-identical problem five minutes after reading an explanation only tested my short-term memory; two weeks later on a quiz, I missed the exact same step again.
6. **100KB prompt drift.** Every time the AI slipped up, we added more rules to `AGENTS.md`. Past 100 KB of instructions, long chats still forgot flashcards, scheduled deadlines on my Friday rest night, or left mastered items sitting in active tables.

To fix these problems—working with my dad on the harness and validator scripts—I combined findings from empirical learning-science research (Koedinger et al., 2023 *PNAS* on ~7 unhinted practice opportunities per skill; Kestin et al., 2025 *Nature Scientific Reports* Harvard physics AI-tutor RCT; worked examples, dynamic geometry boundary labs, misconception prediction, and Math Academy's FIRe implicit spaced repetition) with the agent engineering patterns shared by Lauren Tan ([`@poteto`](https://github.com/poteto)) in `pstack` and `brainmaxxing`. Night after night in my own study routine, we refined the workflow:

- **Run a 3-minute visual probe before any new chapter** so basics I already know are skipped right away;
- **Trace homework errors to the *first* invalid step** and cap my Active Focus Pool at **5 items total (2 per subject)**;
- **Replace leading hint chains with one offline interactive HTML lesson** (predict on a clean figure first → inspect visual bars before equations → drag a slider until the premise breaks → solve blank dot-grid transfer problems);
- **Separate 90-second ice-breaker drills from multi-day unhinted graduation** (`0/5` to `5/5`);
- **Lock easily forgotten rules into zero-dependency Python check scripts** that fail loudly with exact line numbers and fixes.

With this workflow running every day, I stopped wasting evenings re-reading things I already knew, and my study efficiency has been climbing steadily. **StudyStack** is the clean, privacy-free open-source toolkit distilled from my project—whether you're a student or adult self-learner studying for yourself (`mode: "self"`), or a parent/tutor helping manage and print materials alongside a K-12 learner (`mode: "companion"`).

---

## Preview Two Core Outputs (Zero Install)

After cloning or downloading this repo, double-click either standalone file to open it in any browser (100% offline, no local server required):

1. **[Interactive Lesson Demo: `examples/demo-lecture-right-triangle-circles.html`](examples/demo-lecture-right-triangle-circles.html)**
   - Pick a wrong intuition option at Step 0 to see targeted misconception feedback before Step 1 unlocks;
   - Step through the aligned colored tangent bars to *see* why `a + b − c = 2r` before writing algebra;
   - Drag the **∠C angle slider** away from `90°` to watch the corner square deform into a kite and see `(a + b − c) / 2` stop holding.
2. **[Offline Progress Dashboard Demo: `examples/self-learner-vault/board.html`](examples/self-learner-vault/board.html)**
   - View the 5-slot Active Focus Pool, target-date countdowns, per-subject `0–5` distributions, and recent study logs on one page.

---

## 5-Minute Quick Start

> Requirements: `python3` (3.10+) and `node` (18+), with zero third-party packages.

### 1. Clone and Build the Agent Bundles

```bash
git clone https://github.com/junxi-lab/study-stack.git
cd study-stack
npm run build:harnesses
```

### 2. Initialize Your Private Study Vault (Outside `study-stack`)

Keep your personal study folder separate from `study-stack` so your notes stay private and `git pull` upgrades never touch your records:

```bash
# Mode A: Studying for yourself (e.g., Calculus + Python Systems, Sunday rest day: 6 = Sun)
python3 tools/init_vault.py \
  --root ../my-study-vault \
  --mode self \
  --subjects "calculus:Calculus,python-systems:Python Systems" \
  --rest-weekdays 6

# Mode B: Parent / tutor companion mode (e.g., Maths + Physics, Friday rest day: 4 = Fri)
python3 tools/init_vault.py \
  --root ../family-study-vault \
  --mode companion \
  --subjects "maths:Mathematics,physics:Physics" \
  --rest-weekdays 4
```

### 3. Load Into Your AI Tool & Run

- **Claude Code**: From your vault folder, run `claude --plugin-dir ../study-stack/dist/claude-code` and type **`/study-stack:study-mode`**.
- **Cursor**: Load local plugin `study-stack/dist/cursor`, open your vault folder, and type **`/study-mode`**.
- **Codex / Antigravity / OpenCode**: Run `mkdir -p ../my-study-vault/.agents && ln -s "$(pwd)/dist/universal/skills" ../my-study-vault/.agents/skills`, open your vault folder, and type **`/study-mode`**.
- **Tencent WorkBuddy / CodeBuddy**: `npm run build:harnesses` (or `npm run pack:workbuddy`) generates the self-contained single-skill archive `dist/study-stack-workbuddy.zip`; upload it in WorkBuddy's Skills panel (or copy/symlink `dist/workbuddy/study-stack/` into `~/.workbuddy/skills/` or `~/.codebuddy/skills/`). Open your vault folder and invoke the **`study-stack`** skill in plain language.

Full setup steps and vault file layout are in **[Chapter 1 — 5-Minute Setup & Vault Structure](docs/guide/01-quickstart.md)**.

---

## Every Skill Explained: What It Does & How to Use It

Following `@poteto`'s `pstack` design, **`/study-mode`** is the single always-loaded entry point in your system prompt (zero context bloat). All 10 leaf skills set `disable-model-invocation: true` and stay unloaded until needed.

In daily study, start your message with **`/study-mode` + what you want to do** (`/study-stack:study-mode` in Claude Code):

### 1. Front Door & Setup

#### `study-mode` — Central Router & Playbook Dispatcher
- **What it does**: Matches your prompt to one of 9 structured playbooks, copies the playbook's steps verbatim into the agent's live todo list (requiring explicit `skip: <reason>` if a step does not apply), loads only the needed leaf skills, and runs validator scripts before finishing. Steps aside automatically for quick single-fact questions.
- **How to use**: Prefix any study task with `/study-mode` and describe your goal in plain words.

#### `setup-study` — Private Vault & Rhythm Wizard
- **What it does**: Asks up to 5 setup questions, writes `study.config.json`, runs `init_vault.py` to create `weakness-ledger.md`, `weakness-archive.md`, and per-subject `profile.md`, `ledger.md`, `log.md`, and `lessons/`, and verifies everything with `check_vault.py`.
- **How to use**:
  > `/study-mode` Set up my study vault: self mode, subjects maths/physics/english, 75 min daily budget, 22:00 stop time, Friday off, Anki TSV flashcards.

---

### 2. Core Daily Study Loop

#### `micro-probe` — 3-Minute Visual Route-Selection Probe
- **What it does**: Before lecturing a new chapter, breaks the topic into 3–5 core building blocks. Each item uses a clean diagram and takes `<=45 seconds`, asking only **the first move/equation + one changed condition that makes the rule break** (clearing unfamiliar second-language terms via flashcards first, and tagging overlapping curricula as `A covered / B delta / C net-new`). Passed blocks skip the conceptual lecture completely.
- **How to use**:
  > `/study-mode` My class starts tangent segments and incircles next week. Run a 3-minute micro-probe first so we skip what I already know.

#### `new-lesson` — Teach or resume a chapter

Probe prior knowledge, model one example, withdraw support and ask for closed-book recall. Resume after sleep with independent mixed practice. Live tutoring waits for answers. Companion preparation separates learner tasks from the teacher key.

> `/study-mode` Teach me moments from scratch. I have 20 minutes today and tomorrow is a rest day.

> `/study-mode` Plan my next 20 minutes from due reviews and active focus. No exercises yet.

#### `diagnose-work` — High-Res Photo Verification & First-Break Triage
- **What it does**: Grades typed drafts or photographed handwritten work without hallucination—inspecting high-res original crops, transcribing visible writing before judging, tallying visible red-ink marks independently without fudging totals, and marking unclear ink as `UNREADABLE` rather than an error. Traces reasoning to the **first invalid step** (marking downstream ripple steps as `blocked / untested`) and routes it 3 ways:
  1. Missing fact, formula premise, or term → immediate flashcards (`memory-cards`);
  2. One-off slip on an already-solid skill → note in `log.md` only, no weakness ID;
  3. Concept or route-selection gap → merge or open in `weakness-ledger.md` while enforcing the Active Focus Pool cap (`<=5` total, `<=2` per subject). Every missed sub-part still receives concise written feedback right away (the `<=1` cap limits interactive HTML micro-lessons only), and substantive errors or blank items enter a parallel `track: "correction"` queue on the dashboard until verified or retired. Also scans unhinted correct multi-step problems for implicit review credit (FIRe).
- **How to use**:
  > `/study-mode` Check `physics/2026-12-06-quiz.jpg`—find the first invalid step on each missed problem, make flashcards if I missed a premise, and update my ledger.

#### `micro-lesson` — 5–10 Minute Single-Point Interactive HTML Lesson (`lecture-v4`)
- **What it does**: Whenever you get stuck or hit a diagnosed gap, builds one standalone offline `.html` file (`templates/lecture-v4/`) instead of dragging you through leading Socratic questions:
  1. **Step-0 Predict Gate**: Clean diagram + 2–3 intuition choices with misconception feedback before Step 1 unlocks;
  2. **Visual Strip**: Proportional colored bars exposing the relationship before equations;
  3. **Boundary-Breaking Slider Lab**: Live slider/toggle flipping between `Valid` and `Breaks` (with static dual-state figures built in for printing);
  4. **Faded Half-Step + 1–2 Blank Dot-Grid Transfer Items**: Separate teacher key for transfer, assembled and spoiler-checked via `build_lecture.py`.
- **How to use**:
  > `/study-mode` I keep confusing how to find the circumradius vs. inradius of a right triangle. Build me a single-point interactive HTML lesson.

#### `drill-and-verify` — 90s Flash Drills, 15m Pocket Sheets & Full Graduation Sheets
- **What it does**: Separates fast ice-breaking from full graduation across three formats: ① **90-second first-break flash drills** (3 items = 5 min; draw the auxiliary line + write the core bridge equation only, advancing `1/5 -> 3/5`); ② **15-minute half-page pocket sheets** (screen-free daytime practice with an honesty check box and zero evening debt if unfinished); ③ **Controlled full-task graduation sheets** (required for `3/5 -> 4/5` and mandatory for all flash-banned skills like multi-step algebra, significant figures, enumeration, or proof ordering). Converts lessons/sheets to clean A4 PDFs with separate answer keys via `print_lecture.py`.
- **How to use**:
  > `/study-mode` Build a 5-minute (three 90-second items) first-step flash drill for my active geometry focus item.

---

### 3. Memory & Quality Assurance

#### `memory-cards` — Atomic FSRS Flashcards & Multi-Format Exporter
- **What it does**: Enforces "understand first, one atomic fact per card, self-contained front, formula paired with validity condition." Validates every batch with `check_cards.py` (catching unclosed `:::` fences, unbalanced `$` math, bloated backs, or `"as shown above"` prompts) and exports to **Anki TSV**, **CSV**, **Markdown**, or **InkBrook (`inkbrook`)**.
- **How to use**:
  > `/study-mode` Turn today's electromagnetic induction direction rules into atomic flashcards and export an Anki TSV file.

**InkBrook MCP** · Ask `/study-mode` to check which physics cards are missing, then import selected files. The [management playbook](skills/study-mode/playbooks/card-management.md) works with native MCP tools or an authenticated Codex CLI (`codex mcp login junjingxiyu` for an already configured server). Run `python3 tools/card_mcp.py --subject Physics optics.md` for a read-only comparison. Only `--apply` writes cards. Use `--server` to select another compatible connection.

**Learning analysis** · Opt in within `study.config.json` under `flashcards` by adding `"learning": {"enabled": true, "server": "junjingxiyu", "minutes_per_subject": 5, "subjects": {"math": "Mathematics"}}`. Map local slugs to exact MCP names or IDs. Unmapped slugs default to the vault subject name. The Python adapter uses a signed-in Codex CLI with learning read permission.

Run `python3 tools/card_learning.py --root VAULT` for the last seven days or add `--finish` for a compact receipt. `lesson_plan.py` automatically allocates a time box per subject with active cards due by the end of today. Set minutes to 0 for analysis only or pass `--offline` to skip MCP. Group-only, historical or incomplete data never trigger new review blocks. Self-ratings never change mastery.

#### `review-material` — Linters, Real Screenshots & Independent Read-Only Review
- **What it does**: Stops the AI from grading its own draft or substituting an older example for a new missed problem. Runs `build_lecture.py --check [--source-date YYYY-MM-DD]`, `check_svg.py`, and `check_cards.py` first, captures desktop light (`1280px`), desktop dark (`1280px`), and mobile (`390px`) screenshots (or rendered PDF pages), and dispatches `agents/study-reviewer.md` in a read-only context to enforce **Source-Problem & Sub-Break Alignment** alongside visual/pedagogical checks, scoring **Artifact Verdict** (`SHIP / REVISE / REWRITE`) and **Task Completeness** separately.
- **How to use**: Runs automatically inside lesson and drill playbooks, or explicitly:
  > `/study-mode` Run `review-material` with desktop/mobile screenshots and independent review on `maths/lessons/tangent-radius.html`.

---

### 4. Mastery Graduation & System Self-Improvement

#### `study-finish` — 0–5 Mastery Reconciliation & Dashboard Refresh
- **What it does**: Closes a study session by updating `weakness-ledger.md` strictly from unhinted evidence (same-day post-lesson caps at `2/5`; 1 delayed unhinted pass or 90s drill reaches `3/5`; `>=2` unhinted passes across distinct days with `>=1` full task graduates to `4/5` and moves to `Closed or Merged`; `>=14`-day spiral check reaches `5/5`). Runs `check_vault.py`, rebuilds offline `board.html` via `build_board.py`, and outputs a 4-part closing receipt.
- **How to use**:
  > `/study-mode` Wrap up today's session: I solved fresh full variant #2 in maths unhinted, and missed the boundary check on #5. Update my ledger and `board.html`.

#### Review scheduling and session close

Opt in with `"planning":{"start":"2026-12-27","require_handoff_from":"2026-12-27"}` in `study.config.json`. Choose your own migration dates. The first activates checks against focus dates, explicit verification dates and 14-day retention. The second requires a same-day evidence anchor and an explicit handoff for each new observation. Before switching, register outstanding reviews and reconcile legacy lesson IDs and anchors.

1. Pipe the [handoff array](skills/study-finish/SKILL.md) to `python3 tools/record_lesson.py --root VAULT --subject SLUG --date YYYY-MM-DD`. Preview and add `--apply` to write it.
2. `python3 tools/lesson_plan.py --root VAULT` reconciles stable IDs across today's work, deferrals and blocked tasks. It never changes grades.
3. `python3 tools/build_board.py --root VAULT --finish` validates the vault and produces the plan and dashboard in one pass. The remaining budget defaults to zero. Override it with `--minutes N`, or skip card reads with `--offline`. For custom dashboards, add `--bundle` to emit the plan, agenda fragment and full HTML without writing files.

#### `study-correct` — Trust Pyramid Guardrails & Weekly Vault Meditation
- **What it does**: Inspired by `@poteto`'s `/correct` and `brainmaxxing`'s `/ruminate` + `/meditate`. Whenever an AI mistake recurs, locks the fix into schema, Python linters (`tools/*.py`), unit tests (`tests/`), or HTML templates before touching prose. On weekly/monthly runs, scans `log.md` for items stuck at `1/5` over 14 days, archives old closed rows to `weakness-archive.md`, and prunes stale snapshots.
- **How to use**:
  > `/study-mode` Run weekly maintenance: archive old closed items, prune stale snapshots, and scan the last two weeks of logs for hidden recurring blockers.

---

## Playbook Routing & Local Python Toolchain

When `/study-mode` runs, it selects one of 9 playbooks (`skills/study-mode/playbooks/`) backed by zero-dependency Python validators (`tools/`):

| Scenario | Playbook | Core Skills & Validators |
|---|---|---|
| Audit or import InkBrook cards | `card-management.md` | `memory-cards` → `card_mcp.py` |
| Starting a new chapter or module | `new-topic.md` | `new-lesson` → `micro-probe` → `micro-lesson` → `drill-and-verify` |
| Grading homework, exam photos, or errors | `diagnose-work.md` | `diagnose-work` → `memory-cards` → `micro-lesson` → `study-finish` |
| Stuck on a problem or confusing two ideas | `explain-concept.md` | `micro-lesson` → `review-material` (`check_svg.py` + reviewer) |
| Authoring 90s flash drills or pocket sheets | `flash-and-pocket.md` | `drill-and-verify` → `review-material` → `print_lecture.py` |
| Verifying `3/5` items for `4/5` graduation | `mastery-graduation.md` | `drill-and-verify` → `diagnose-work` → `study-finish` |
| Wrapping up a session & refreshing board | `finish-session.md` | `study-finish` → `check_vault.py` → `build_board.py` |
| Weekly review, archiving & linter hardening | `weekly-hygiene.md` | `study-finish` → `study-correct` → `npm test` |
| Authoring a new subject pack or diagram helper | `author-subject-pack.md` | `micro-lesson` (`figlib.py`) → `memory-cards` → `review-material` |

See **[Chapter 3 — The Trust Pyramid & Local Script Reference](docs/guide/03-trust-pyramid.md)** for a reference for local scripts in `tools/`.

---

## Language Support, Privacy & Testing

- **Bilingual study content & table headers**: Chat prompts, interactive HTML lessons (`lang="en"` or `lang="zh-CN"`), offline `board.html` dashboards, flashcards (Anki TSV, CSV, Markdown, and InkBrook `::` / `:::`), and vault Markdown headings/table headers work natively in both English and Chinese. Pass `--language zh-CN` to `init_vault.py` (or set `"language": "zh-CN"` in `study.config.json`) to scaffold Chinese section headings and table headers (`## 当前主攻池`, `| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |`, `待定位`, `主攻1`, `并入 #NN`). Both `check_vault.py` and `build_board.py` accept English and Chinese headers seamlessly while keeping standard filenames (`weakness-ledger.md`, `profile.md`).
- **Strict privacy boundary**: Keep your personal exam scans, grades, and daily logs in a separate private folder or private repository outside `study-stack`.
- **Run all checks locally**: `npm test` runs the Python unit tests, sample vault checks, and multi-harness link verification across `universal`, `claude-code`, `cursor`, and `workbuddy`.
- **Acknowledgments & License**: Architecture inspired by Lauren Tan's ([`@poteto`](https://github.com/poteto)) `pstack` and `brainmaxxing`. Released under the [MIT License](LICENSE).

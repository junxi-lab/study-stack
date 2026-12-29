# Changelog

All notable changes to **StudyStack** are documented in this file.
This project follows [Semantic Versioning](https://semver.org/):

- **`0.2.x`** — Hardening, bug fixes, and real-world multi-subject canary validation.
- **`0.3.x`** — New lessons, cross-session planning and behavioral checks.
- **`1.0.0`** — First stable release after sustained multi-subject verification.

## [0.3.1] - 2026-12-29

### Added
- **Structured `@lesson` handoffs & single-pass session close**:
  - `tools/record_lesson.py` and `tools/lesson_records.py` validate and batch-record `@lesson` handoff entries into `<subject>/log.md` with dry-run preview before `--apply`.
  - `tools/plan_view.py` and updated `tools/lesson_plan.py` reconcile stable weakness/lesson IDs across today's work, deferrals, awaiting-return items, and deadline conflicts without mutating grades.
  - `tools/build_board.py --finish` validates the vault and produces the daily plan and `board.html` in one pass (remaining budget defaults to `0`; supports `--minutes N`, `--offline`, and `--bundle` for custom dashboards).
  - `tools/check_vault.py` supports opt-in planning-window checks (`planning.start` and `planning.require_handoff_from` in `study.config.json`) enforcing focus dates, explicit verification dates, 14-day retention follow-ups, same-day evidence anchors, and `@lesson` handoffs.
- **Optional InkBrook MCP sync & read-only learning analysis**:
  - `tools/card_learning.py` reads 7-day InkBrook review history and emits compact `--finish` receipts; `tools/lesson_plan.py` allocates shared daily due-card time blocks per subject when opted in via `flashcards.learning` (older servers provide group evidence only; self-ratings never change mastery).
  - `tools/card_mcp.py` and `skills/study-mode/playbooks/card-management.md` provide read-only card inventory, full-card comparison, guarded explicit `--apply` import, operation status lookup, and readback verification via native MCP tools or an authenticated Codex CLI.
- **Regression tests**: Added `tests/test_card_learning.py`, `tests/test_card_mcp.py`, and `tests/test_review_handoff.py` (107 total Python tests).

### Changed
- **Derive formulas & explain key steps before use**: Updated `skills/new-lesson/SKILL.md` and `skills/micro-lesson/SKILL.md` so every teaching section connects concrete cases to general rules and explains where new factors, offsets, and key moves come from before applying them; added a blocking reasoning check in `agents/study-reviewer.md`.

### Upgrade
- All new planning-window checks and InkBrook integrations are opt-in in `study.config.json` (`planning` and `flashcards.learning`); existing vaults and logs continue working unchanged.
- Before enabling `planning.start` / `planning.require_handoff_from`, register open reviews and reconcile legacy lesson IDs and anchors.

## [0.3.0] - 2026-12-24

### Added
- Start or resume a chapter through `/study-mode`. The new `new-lesson` skill moves from a brief probe to a worked example, faded practice, closed-book recall and delayed transfer.
- `tools/lesson_plan.py` reads per-block `@lesson` entries and the active focus pool. It accounts for rest days, shared daily capacity, duplicate weakness IDs and deadlines. It writes no records and sends no notifications.
- The [English guide](docs/guide/02-anti-fluency-loop.md) and [Chinese guide](docs/guide/02-anti-fluency-loop.zh-CN.md) include a two-session example. Regression tests exercise lesson decisions, scheduling, student materials and the extracted WorkBuddy bundle.

### Changed
- Syllabus coverage guides the probe. Only demonstrated knowledge can exempt a block. A pre-instruction miss selects teaching without creating a weakness or changing a grade.
- The dashboard excludes scheduling metadata from activity and evidence summaries. Keep the normal dated log entry for actual study.

### Upgrade
- Existing logs need no migration. New structured entries enable automatic resumption. Without them, the tutor consults earlier evidence.
- Build and print checks now reject embedded independent answer keys. Move those answers to a separate teacher file before rebuilding an older lesson. Only the faded step may include feedback for that step. See the [demo teacher key](examples/demo-lecture-right-triangle-circles-key.md).

## [0.2.6] - 2026-12-16

### Fixed
- The dashboard now counts log entries such as `- <a id="probe"></a>2026-12-05: Follow-up` when calculating recent activity and the latest log date for each subject. Rebuild `board.html` after upgrading. Existing logs need no changes.
- Regression tests cover plain and bold dates, anchors before and after dates, English and Chinese punctuation, invalid calendar dates, and dates that appear only in anchor IDs or prose.

## [0.2.5] - 2026-12-08

### Added
- **Full Tencent WorkBuddy / CodeBuddy single-skill compatibility (`dist/workbuddy/study-stack/` & `dist/study-stack-workbuddy.zip`)**:
  - `scripts/generate-harness-trees.mjs` now compiles a 4th self-contained target (`dist/workbuddy/study-stack/`) following the standard single-skill layout (sole top-level `SKILL.md` + `scripts/` + `references/{playbooks,skills,agents}/` + `assets/templates/`), flattening all 21 bundled leaf skills and principles into frontmatter-free `references/skills/<name>.md` files so recursive `**/SKILL.md` scanners never trigger multi-skill rejection or 22-skill context bloat.
  - Added canonical WorkBuddy bilingual frontmatter description and runtime notes in `skills/study-mode/workbuddy-runtime.md`, with deterministic link, frontmatter, sole-`SKILL.md`, and code-region `<skill-dir>/scripts/` validation in `--check`.
  - Extracted shared zero-dependency path helpers in `tools/_paths.py` so `build_lecture.py` and `init_vault.py` auto-resolve `assets/templates/` when run standalone from `scripts/`, and `check_vault.py` / `check_svg.py` dynamically emit `scripts/` vs. `tools/` in `Fix:` hints.
  - Added zero-dependency deterministic ZIP packager `scripts/pack_workbuddy.py` (wired into both `npm run build:harnesses` and `npm run pack:workbuddy` -> `dist/study-stack-workbuddy.zip`, supporting default `study-stack/SKILL.md` and optional `--flat` root layout).
  - Updated `review-material`, `micro-lesson`, `diagnose-work`, and `explain-concept` / `new-topic` playbooks with explicit no-silent-pass environment fallbacks when a host client lacks headless browser capture or read-only subagents.
  - Added `tests/test_workbuddy_bundle.py` (49 total Python unit tests) verifying sole `SKILL.md`, ZIP layouts, dynamic `Fix:` hints, and end-to-end standalone execution from an isolated extracted archive.
  - Updated bilingual README and Chapter 1 Quickstart guides with WorkBuddy GUI ZIP upload and local skills directory installation steps.

## [0.2.4] - 2026-12-06

### Fixed
- **Automatic offline dashboard refresh across session-closing skills and playbooks**: Added `python3 <study-stack>/tools/build_board.py --root <vault-root>` alongside `check_vault.py` in `skills/study-finish/SKILL.md`, `skills/study-mode/playbooks/finish-session.md`, `skills/study-mode/playbooks/weekly-hygiene.md`, and `skills/study-mode/playbooks/diagnose-work.md` (and rebuilt all `dist/{universal,claude-code,cursor}/` harness trees) so `board.html` stays automatically synced after every session close, diagnostic triage, and weekly hygiene pass.
- **InkBrook (溪语记忆卡) flashcard dialect name**: `tools/check_cards.py` now uses `inkbrook` as the canonical `--dialect` and `--format` for 溪语记忆卡 rules (`- Front :: Back`, blank-line `:::` fences, no bare `#tag`). `xiyu` remains a backward-compatible alias for both check and export. READMEs, the Trust Pyramid guide, `memory-cards`, `setup-study`, unit tests, and the rebuilt `dist/{universal,claude-code,cursor}/` trees use the same names.
- **Bastani et al. citation year**: READMEs and `principle-evidence-over-exposure` now cite Bastani et al., 2025, *PNAS* (unconstrained GPT-4) instead of Bastani et al., 2024. Harness copies of the principle skill were rebuilt to match.

## [0.2.3] - 2026-12-06

### Added
- **Native Chinese table headers, section headings & bilingual dashboard (`zh-CN`)**:
  - `tools/check_vault.py` now natively validates both English and Chinese canonical table headers (subject tables `编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验`, focus pool `顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期`, closed/archive tables `编号 | 动作 | 当时等级 | 销号日期或并入的编号 | 验收或并号依据` / `本科验收或并号依据`), bilingual section headings (`当前主攻池` / `已销号或已并号` / `已销号或已并号归档`, Chinese `profile.md` headings), Chinese log headers, snapshot pointers (`日志` / `台账 #N` / `挂帐 #N` / `弱项 #N`), and rubric tokens (`待定位`, `主攻1..N`, `并入 #NN`, `目标 5/5`), while still rejecting mixed EN/ZH table headers.
  - `tools/init_vault.py` adds `--language` / `--lang` (e.g., `--language zh-CN`) and scaffolds Chinese headings, Chinese table headers, Chinese rubric, and Chinese per-subject templates when `language` starts with `zh`, passing `check_vault.py` out of the box.
  - `tools/build_board.py` parses both English and Chinese tables via shared canonical column specs, strips both ASCII `:` and Chinese fullwidth `：` in `log.md` entries, excludes `并入 #NN` merged rows from graduated counts, and renders a localized Chinese `board.html` UI when `language` starts with `zh`.
  - Added 10 new Python unit tests across `test_check_vault.py`, `test_init_vault.py`, `test_build_board.py`, and `test_read_vault.py` (46 total tests) and updated bilingual README, quickstart, Trust Pyramid FAQ, and `setup-study` / `study-finish` skills.

## [0.2.2] - 2026-12-06

### Fixed
- **Strict lesson-reuse boundary (prevent substituting old examples for new misses/repeat errors)**: Tightened `playbooks/diagnose-work.md`, `playbooks/explain-concept.md`, and `skills/micro-lesson/SKILL.md` so newly submitted missed problems and repeat errors must anchor on the selected focus problem's actual diagram/prompt and every sub-break exposed on that problem—never substituting an older example under the same weakness ID as the primary entry. Standalone reuse is restricted to concept prep with no new missed submission, full sub-break coverage, and verified unread status (previously delivered lessons without an explicit unread record count as seen).
- **Independent reviewer source-problem alignment gate**: Added a blocking **Source-Problem & Sub-Break Alignment** check in `agents/study-reviewer.md` (Layer 1) and updated `skills/review-material/SKILL.md` so missed-work/repeat-error reviews cannot skip task-completeness checks by claiming lesson reuse and must supply the current source problem and sub-break list.
- **Session receipt provenance**: Updated `skills/study-finish/SKILL.md` so closing receipts record each primary lesson's anchored source problem and covered sub-breaks (or explicit 3-condition verification for standalone reuse).

### Added
- **Deterministic stale-lesson linter (`--source-date`)**: Added `<meta name="lesson-date">` and `<meta name="source-problem">` to `templates/lecture-v4/skeleton.html` and `--source-date YYYY-MM-DD` validation (`STALE_LESSON_LINK`) with unit tests to `tools/build_lecture.py`.

## [0.2.1] - 2026-12-06

### Fixed
- **Broken principle paths in hub router**: Added the missing `principle-` prefix to all 12 entries in `skills/study-mode/SKILL.md` so `skills/principles/<name>/SKILL.md` (and flattened `dist/*/skills/<name>/SKILL.md`) resolves cleanly.
- **InkBrook (`inkbrook`, alias `xiyu`) flashcard dialect & CSV export**: Rewrote `tools/check_cards.py` so `--dialect inkbrook` and `--format inkbrook` (with `xiyu` retained as a backward-compatible alias) match real InkBrook (溪语记忆卡) rules (`- Front :: Back` single-line cards, first-blank-line `:::` fenced cards, no bare `#tag` lines, heading-touching-`:::` trap detection, and code-block-safe `$` / vague-front checks). Added RFC-4180 `csv` export and fixed `markdown-fsrs` -> `markdown` in `skills/setup-study/SKILL.md`.
- **Anti-spoiler & student copy hygiene**: Removed the Step-0 prediction hint from the flagship demo hero card (`examples/demo-lecture-right-triangle-circles.src.html`) and removed internal ledger labels (`2/5`) from student-facing `.end-card` copy in both the demo and `templates/lecture-v4/skeleton.html`.
- **Single-source snapshot limit**: Replaced hardcoded `<=150 chars` rules in `skills/study-finish/SKILL.md` and `skills/study-mode/playbooks/finish-session.md` with `limits.snapshot_max_chars` (default `180` in `study.config.json`).
- **Self-contained harness bundles & Cursor manifest**: `scripts/generate-harness-trees.mjs` now bundles `tools/` and `templates/` into every `dist/{universal,claude-code,cursor}/` target, emits Cursor's manifest at `dist/cursor/.cursor-plugin/plugin.json`, and verifies Claude Code `/study-mode` -> `/study-stack:study-mode` rewriting hits >=1 match.
- **Shared tool helpers & WIP test fix**: Extracted shared SVG box/width geometry into `tools/_svg_geom.py` (eliminating `0.56` vs `0.54` drift between `figlib.py` and `check_svg.py`), exposed public `split_table_line`/`parse_table_dicts` in `tools/check_vault.py` for `build_board.py` and `read_vault.py`, removed unused `config_path` param, and fixed `test_catches_per_subject_focus_wip_cap` to genuinely test `focus_per_subject_max`.

### Added
- **Trust Pyramid harness link & version linter**: `node scripts/generate-harness-trees.mjs --check` now enforces `package.json` == `plugin.json` version parity and verifies every internal `skills/`, `playbooks/`, `agents/`, `tools/`, and `templates/` path referenced across skills resolves in every compiled harness tree.

## [0.2.0] - 2026-12-05

### Added
- Initial open-source release of StudyStack: single-hub `/study-mode` router, 8 task playbooks, 9 leaf skills, 12 atomic pedagogical principles, independent read-only `agents/study-reviewer.md`, Lecture v4 offline template + flagship interactive geometry demo, zero-dependency Python stdlib toolchain (`init_vault.py`, `check_vault.py`, `read_vault.py`, `build_lecture.py`, `print_lecture.py`, `figlib.py`, `check_svg.py`, `check_cards.py`, `build_board.py`), runnable `examples/self-learner-vault/`, bilingual README & 3-chapter guide, and multi-harness compiler.

# Chapter 3 — The Trust Pyramid & Local Script Reference

While running my multi-subject study setup, my prompt rules eventually grew past 100 KB—yet in long sessions, the model still occasionally scheduled target dates on my Friday rest night, left `placeholder` hints inside practice inputs, or forgot to move `4/5` graduated items out of active tables.

Borrowing Lauren Tan's ([`@poteto`](https://github.com/poteto)) **Trust Pyramid** from `pstack` (*"encode lessons in structure, not longer prose"*), StudyStack pushes hard invariants down into zero-dependency Python validators. Whenever an edit breaks a rule, the script exits with a non-zero status naming the file, line, and fix before session wrap-up can complete.

---

## 1. `tools/` Reference (Zero-Dependency Python Toolchain)

Every script uses only the Python standard library. During `/study-mode` sessions, the AI runs them automatically; you can also invoke them directly to initialize a vault, record `@lesson` handoffs, plan a study block, sync InkBrook cards, export flashcards, or print an A4 lesson PDF:

| Script | When It Runs | Purpose & Command |
|---|---|---|
| `init_vault.py` | Manually once at setup | Scaffolds a private study vault (`study.config.json`, `weakness-ledger.md`, and per-subject `profile.md`, `ledger.md`, `log.md`, `lessons/`) without overwriting existing files. |
| `check_vault.py` | Automatically after ledger edits | Validates focus-pool caps (`<=5` total, `<=2` per subject), blocks target dates on rest days, flags `4/5` items left in active tables, warns on stale `profile.md` snapshots (>14 days), and enforces opt-in `planning` window rules (`start`, `require_handoff_from`).<br>`python3 tools/check_vault.py --root ../my-study-vault` |
| `record_lesson.py` & `lesson_records.py` | At session close / handoff | Validates and batch-records `@lesson` JSON handoffs (both delayed reviews and parallel `track: "correction"` items) under a dated anchor in `<subject>/log.md`; previews by default and writes only with `--apply`.<br>`python3 tools/record_lesson.py --root ../my-study-vault --subject maths --date YYYY-MM-DD --apply` |
| `lesson_plan.py`, `lesson_policy.py` & `plan_view.py` | Plan or resume | Read-only planner reconciling stable IDs across `@lesson` handoffs, open written corrections (`Awaiting corrections`), the active focus pool, and optional InkBrook due cards within the shared daily budget; reports today's queue, deferrals, awaiting items, and deadline conflicts.<br>`python3 tools/lesson_plan.py --root ../my-study-vault --minutes 20 [--subject maths] [--offline]` |
| `build_board.py` | Automatically at wrap-up | Builds the offline progress dashboard (`board.html`). Add `--finish` to validate the vault and produce the daily plan + `board.html` in one pass (defaults to `--minutes 0`; supports `--offline` and `--bundle`).<br>`python3 tools/build_board.py --root ../my-study-vault --finish` |
| `read_vault.py` | Automatically during lookups | Extracts a single weakness ID (`--item 2`), Markdown section (`--section`), or stripped HTML text (`--text`) so long histories never flood context. |
| `build_lecture.py` | Automatically when building HTML lessons | Assembles `.src.html` into a standalone offline `.html` file and blocks `placeholder` hints, prediction buttons inside quizzes, embedded independent answer keys, missing `.lab-print-pair` figures, or stale lessons older than `--source-date` (`STALE_LESSON_LINK`).<br>`python3 tools/build_lecture.py --check [--source-date YYYY-MM-DD] lesson.html` |
| `print_lecture.py` | On demand for paper handouts | Uses local Chrome/Chromium to expand an interactive HTML lesson into a clean A4 PDF and moves only faded-step feedback to the last page. Keep independent answers in a separate file.<br>`python3 tools/print_lecture.py lesson.html` |
| `figlib.py` & `_svg_geom.py` | Called when drawing geometry | Builds coordinate-exact SVGs with step visibility attributes (`data-steps`) and automatic label collision avoidance. |
| `check_svg.py` | Automatically on SVG pages | Audits each step state for overlapping labels, line collisions, `viewBox` clipping, and disallowed SVG `transform` attributes.<br>`python3 tools/check_svg.py lesson.html` |
| `check_cards.py` | Automatically after card creation / Manually for export | Validates Markdown flashcards for missing backs, unbalanced `$` math delimiters, and context-dependent prompts ("as shown above"), and exports to Anki TSV, CSV, Markdown, or InkBrook. |
| `card_learning.py` | Optional daily review check / session close | Read-only 7-day InkBrook learning analysis and compact `--finish` receipt via configured MCP / Codex CLI (self-ratings never change mastery).<br>`python3 tools/card_learning.py --root ../my-study-vault [--subject maths] [--finish]` |
| `card_mcp.py` | On demand for InkBrook card sync | Read-only InkBrook MCP inventory and full-card comparison; writes only with explicit `--apply` plus operation receipt and readback verification.<br>`python3 tools/card_mcp.py --subject Physics optics.md` |

---

## 2. Flashcard Validation & Export (Anki / CSV / Markdown / InkBrook)

```bash
# 1. Validate flashcards (auto-detects standard and InkBrook syntax)
python3 tools/check_cards.py check ../my-study-vault/calculus/cards.md

# 2. Validate with strict InkBrook rules
python3 tools/check_cards.py check --dialect inkbrook ../my-study-vault/maths/cards.md

# 3. Export to Anki TSV (or --format csv / markdown / inkbrook)
python3 tools/check_cards.py export ../my-study-vault/calculus/cards.md \
  --format anki-tsv -o ../my-study-vault/calculus/cards.tsv
```

Under `--dialect inkbrook` (alias `--dialect xiyu`), `check_cards.py` enforces InkBrook formatting rules:
- Single-line cards require a list marker (`- Front :: Back`);
- Multi-line `:::` cards split front and back on the first blank line without a standalone `::` line;
- Bare `#tag` lines without spaces are rejected, and headings touching `:::` require a blank line in between.

---

## 3. Practical FAQ

### Q1: Can study notes, lessons, ledger table headers, and the dashboard be in Chinese?
Yes. Prompts, interactive HTML lessons (`lang="zh-CN"` switches UI buttons to Chinese), offline `board.html` dashboards, flashcards, and Markdown headings/table headers inside `weakness-ledger.md` and `profile.md` work natively in Chinese.

Pass `--language zh-CN` to `init_vault.py` (or set `"language": "zh-CN"` in `study.config.json`) to scaffold Chinese section headings and table headers (`## 当前主攻池`, `| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |`, `| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |`, `待定位`, `主攻1`, `并入 #NN`). Both `check_vault.py` and `build_board.py` parse English and Chinese headers natively while keeping standard filenames (`weakness-ledger.md`, `profile.md`).

### Q2: How do I permanently stop a recurring AI mistake?
Run the `study-correct` loop:
> `/study-mode` Run weekly maintenance (`weekly-hygiene`): the AI keeps doing [issue]. Use `study-correct` to add a failing unit test first and enforce it in the Python validator script.

---

Back to: [Human Guide Index](README.md) · [Main README](../../README.md)

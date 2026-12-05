# 03 — The Trust Pyramid: Why Validators Beat Giant Prompts

Borrowing directly from Lauren Tan's (`@poteto`) engineering principle (*"Encode lessons in structure"*), StudyStack treats repeated AI tutoring mistakes as **system bugs**, not reasons to paste ten more warning paragraphs into `AGENTS.md`.

## Four Layers (Strongest at the Bottom)

1. **Schema & Single Source of Truth (`study.config.json`, `weakness-ledger.md`)**
   - Limits, subjects, and rest days live in one JSON config—never duplicated across 8 markdown files.
   - Raw history stays in append-only `<subject>/log.md`; active bottlenecks stay capped in `weakness-ledger.md`.
2. **Deterministic Linters Whose Errors Name the Fix (`tools/check_vault.py`, `tools/build_lecture.py`)**
   - AI scheduled a due date on your configured rest day? `check_vault.py` exits `1` and prints the exact line and fix.
   - AI left a `4/5` graduated skill sitting in an active table, or exceeded your WIP cap? Blocked immediately.
   - AI accidentally put a `placeholder="Hint: use Pythagoras"` inside a practice input, or dropped a `.predict-gate` into an independent quiz? `build_lecture.py` refuses to assemble the HTML.
3. **Automated Tests (`tests/`)**
   - Every time you catch a real recurring tutoring bug, write a failing unit test first, add the validator check, and prove it catches the mistake.
4. **Prose Rules (`skills/` — Written Last)**
   - Keep natural-language instructions short, sharp, and behind a single hub router (`/study-mode`) so leaf skills never bloat your context window.

## Context Hygiene Tip

Always inspect large logs or ledgers through `tools/read_vault.py`:

```bash
python3 tools/read_vault.py examples/self-learner-vault/weakness-ledger.md --item 2
python3 tools/read_vault.py examples/demo-lecture-right-triangle-circles.html --text
```

This pulls only the exact rows or clean text needed—keeping your agent fast, sharp, and cheap to run.

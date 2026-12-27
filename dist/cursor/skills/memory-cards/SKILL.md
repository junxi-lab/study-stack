---
name: memory-cards
description: Author atomic, self-contained flashcards for memorization gaps, validate with check_cards.py, and export to Anki TSV, CSV, FSRS Markdown, or InkBrook format.
disable-model-invocation: true
---

# Atomic Memory Cards (FSRS-Ready)

Whenever diagnosis, probing, or teaching exposes something that must be recalled verbatim (definitions, formulas + applicability conditions, vocabulary, exam command words, symbols), create and deliver flashcards in the same session.

For cloud inventory or authorized imports, follow the central card-management playbook. Local authoring or export alone never authorizes an upload.

## 1. Content Boundary (What Belongs in Cards vs. Drills)

- **Put in cards**: definitions, formulas *together with their validity condition*, vocabulary/collocations, exam command words (`state` vs. `explain` vs. `show that`), irregular forms, key constants.
- **Keep out of cards**: full multi-step exam problems, long solution chains, generic slogans ("check carefully"), or procedural route-selection tricks (those belong in mixed practice and 90-second flash drills).
- **Understand before memorizing**: explain unfamiliar concepts first, then card only the crisp recall core.
- **Leave quotas and intervals to the SRS app**: card count follows genuine material needs—never artificially inflate or starve a batch.

## 2. Authoring Rules

1. **1 atomic fact per card**; keep single-line backs concise (`<=360` chars).
2. **Self-contained front**: never write `"in the passage above"` or `"as shown earlier"`.
3. **Syntax**: use `Front :: Back` (or `- Front :: Back` for InkBrook) for single-line cards, and wrap multi-line or bulleted cards inside `:::` fences separated by either a single `::` line (canonical Markdown) or the first blank line (InkBrook dialect). Never use `|` as a card delimiter.
4. Check existing card files first—reuse accurate cards instead of duplicating them.

## 3. Mandatory Validation & Export

1. Validate with the deterministic linter until exit code `0`:
   ```bash
   python3 <study-stack>/tools/check_cards.py check <cards.md>
   ```
2. Export to the learner's configured `flashcards.format` in `study.config.json` (`anki-tsv`, `markdown`, `csv`, or `inkbrook`; `xiyu` is also accepted as an alias):
   ```bash
   python3 <study-stack>/tools/check_cards.py export <cards.md> --format <format> -o <output-file>
   ```
3. Report card count, output path, and any warnings honestly.

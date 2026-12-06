---
name: setup-study
description: Initialize study.config.json and scaffold a clean, lint-verified learner vault for self-learners or K-12 companion study.
disable-model-invocation: true
---

# Setup Study Vault

Create a clean, portable, privacy-safe learner workspace driven by `study.config.json`—never hardcoding personal data into skill files.

## Steps

1. **Gather minimal learner configuration** (ask only what is missing; keep it under 5 questions):
   - **Mode**: `self` (independent learner: adult, university, career, exam prep) or `companion` (parent/tutor supporting a K-12 student).
   - **Subjects / Tracks**: e.g., `calculus`, `physics`, `python-systems`, `english-writing`. Use lowercase ASCII slugs for directories.
   - **Human Rhythm Guardrails**: daily study budget in minutes (e.g., `60`–`90`), sleep/stop cutoff (e.g., `"22:00"`), and weekly rest days (`rest_weekdays` as 0=Mon..6=Sun, e.g., `[4]` for Friday off or `[6]` for Sunday off).
   - **Language & Flashcard Target**: primary vault/lesson language (`en` or `zh-CN`; `zh-CN` scaffolds Chinese section headings, Chinese table headers, and Chinese `board.html` UI), flashcard export format (`anki-tsv`, `markdown`, `csv`, or `inkbrook`; `xiyu` is also accepted as an alias).
2. **Write `study.config.json`** in the learner vault root matching `templates/study.config.json`.
3. **Scaffold the vault** using the zero-dependency generator:
   ```bash
   python3 <study-stack>/tools/init_vault.py --config study.config.json --root .
   ```
   (Or pass `--language zh-CN` directly when scaffolding from the default template.) This creates `weakness-ledger.md`, `weakness-archive.md`, and per-subject `profile.md`, `ledger.md`, `log.md`, and `lessons/` without overwriting existing files unless `--force` is explicitly passed.
4. **Verify immediately** with the deterministic linter:
   ```bash
   python3 <study-stack>/tools/check_vault.py --root .
   ```
   Confirm exit code `0`.
5. **Confirm privacy boundary**: remind the user that personal scans, exam scores, and logs stay inside this private vault (and out of public Git remotes if sharing skills).

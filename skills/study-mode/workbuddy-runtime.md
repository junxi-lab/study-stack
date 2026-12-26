---
description: Use for structured AI-assisted learning workflows (学习模式/自学/伴学) including daily planning (今天学什么、安排复测), teaching or resuming a new chapter (学新课、从零教、继续新课) or running a 3-minute probe (新章探底), diagnosing completed work or homework photos for the first break (批改作业/错题分析), generating single-point interactive micro-lessons (单点互动讲义), flashcards and MCP learning analysis, audits and imports (记忆卡学情、查重、导入), closing a study session with 0-5 mastery updates (学习收尾/刷新看板), or weekly vault hygiene. Steps aside automatically for quick factual questions.
---

## 5. WorkBuddy Single-Skill Runtime Notes

- `<skill-dir>` is the folder containing this `SKILL.md` (`scripts/`, `references/`, and `assets/` are bundled inside it—no separate `study-stack` repo clone is needed).
- Run local validators and board scripts via `python3 <skill-dir>/scripts/<script>.py ...` (zero third-party packages; `<skill-dir>/scripts/build_lecture.py` and `<skill-dir>/scripts/init_vault.py` auto-resolve `<skill-dir>/assets/templates/`).
- For `references/agents/study-reviewer.md` and visual screenshot verification: if your WorkBuddy environment supports spawning an independent read-only subagent and browser screenshots, run both before handoff; if either capability is unavailable, never pretend verification passed—explicitly report the inspection gap in your closing receipt and ask the user to inspect the rendered HTML in a browser or run a fresh review session.

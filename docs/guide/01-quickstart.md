# 01 — Quickstart (5-Minute Setup)

StudyStack separates **public skills & tools** (this repo) from your **private learner vault** (your own folder or private repo). Keep them separate so you can upgrade StudyStack freely without leaking personal logs or exam scans.

## Step 1: Pick Your Mode & Scaffold a Vault

Choose the mode that matches how you study:

- **`self` mode** (independent student, engineer, adult learner): You run probes, attempt problems before revealing answers, and reconcile your own ledger.
- **`companion` mode** (parent/tutor supporting a K-12 learner): The AI separates parent-facing diagnosis from clean, spoiler-free student pages, and enforces strict high-res crop checks on photographed work.

Run the zero-dependency scaffolder:

```bash
python3 tools/init_vault.py \
  --root ../my-study-vault \
  --mode self \
  --subjects "calculus:Calculus,python-systems:Python Systems" \
  --rest-weekdays 6
```

*(Weekday codes: `0`=Mon, `1`=Tue, `2`=Wed, `3`=Thu, `4`=Fri, `5`=Sat, `6`=Sun.)*

Check that the brand-new vault passes immediately:

```bash
python3 tools/check_vault.py --root ../my-study-vault
```

## Step 2: Connect Your AI Harness

Build the pre-packaged harness bundles once:

```bash
npm run build:harnesses
```

Then load the matching self-contained folder from `dist/` (each includes `skills/`, `agents/`, `tools/`, and `templates/`):
- **Claude Code**: install `dist/claude-code/` as a plugin → invoke `/study-stack:study-mode`.
- **Cursor**: load `dist/cursor/` (`.cursor-plugin/plugin.json`) → invoke `/study-mode`.
- **Codex / Antigravity / OpenCode**: load `dist/universal/` (or install the skills-only tree with `npx skills add junxi-lab/study-stack` and keep a local clone for `tools/`).

## Step 3: Run Your First Real Loop

Inside your vault directory, try one of three natural prompts:
1. **Starting something new**: *"Start `/study-mode`: I'm beginning Mean Value Theorem in calculus—run a 3-minute micro-probe first."*
2. **Stuck on a problem**: *"Run `/study-mode`: I keep mixing up circumradius and inradius. Build a single-point interactive micro-lesson."*
3. **Finishing a session**: *"Run `/study-mode`: reconcile today's attempts into `weakness-ledger.md` and run `check_vault.py`."*

Next: [02 — The Anti-Fluency Loop & 0–5 Rubric](02-anti-fluency-loop.md)

# Chapter 1 — 5-Minute Setup & Vault Structure

Keep the `study-stack` tool repository separate from your personal study folder as two sibling directories:

```text
workspace/
├── study-stack/          # Public tool repo (skills, HTML templates, and Python scripts — safe to git pull)
└── my-study-vault/       # Private study vault (config, weakness ledger, lessons, and homework photos)
```

Separating the two prevents personal grades or photos from entering a public repository and keeps `study-stack` updates from touching your study notes.

---

## Step 1: Clone and Build Bundles

Confirm `python3` (3.10+) and `node` (18+) are installed, then run:

```bash
git clone https://github.com/junxi-lab/study-stack.git
cd study-stack
npm run build:harnesses
```

Once `OK  generated StudyStack ...` and `OK  packed ...` print, all four self-contained bundles inside `dist/` (`universal`, `claude-code`, `cursor`, `workbuddy`) plus `dist/study-stack-workbuddy.zip` are ready.

---

## Step 2: Create Your Private Study Vault

Choose a mode before initializing:
- **`--mode self`**: For middle/high-school or university self-learners (like me), engineers, and exam takers; the AI speaks to and quizzes you directly.
- **`--mode companion`**: For families or tutors helping a K-12 student photograph work and print sheets; keeps adult-facing diagnosis separate from spoiler-free student handouts, checks original homework photo crops, and tallies visible red-ink marks independently.

From `study-stack`, run one of the commands below (or let the `setup-study` skill guide you interactively):

```bash
# Example 1: Self-learner studying Calculus & Python Systems, resting on Sundays (6 = Sun)
python3 tools/init_vault.py \
  --root ../my-study-vault \
  --mode self \
  --subjects "calculus:Calculus,python-systems:Python Systems" \
  --rest-weekdays 6

# Example 2: Parent/tutor supporting Maths & Physics, resting on Fridays (4 = Fri)
# Pass --language zh-CN to scaffold Chinese section headings and table headers
python3 tools/init_vault.py \
  --root ../family-study-vault \
  --mode companion \
  --subjects "maths:Mathematics,physics:Physics" \
  --rest-weekdays 4
```

*(Weekday codes: `0`=Mon, `1`=Tue, `2`=Wed, `3`=Thu, `4`=Fri, `5`=Sat, `6`=Sun. Pass comma-separated numbers for multiple rest days, e.g. `--rest-weekdays "5,6"`.)*

The generated private vault has this structure:

```text
my-study-vault/
├── study.config.json       # Settings (mode, daily minutes, stop time, rest days, subjects, focus & size caps)
├── weakness-ledger.md      # Master weakness table (Active Focus Pool + per-subject tables + Closed or Merged)
├── weakness-archive.md     # Long-term archive for closed rows rolled out of weakness-ledger.md
├── calculus/
│   ├── profile.md          # Subject goals, strengths, recent snapshots, and active todos
│   ├── ledger.md           # Subject working queue (probe passes and upcoming checks)
│   ├── log.md              # Append-only chronological evidence log
│   └── lessons/            # Standalone offline interactive HTML lessons (.html)
└── python-systems/
    ├── profile.md
    ├── ledger.md
    ├── log.md
    └── lessons/
```

Run the vault checker to confirm exit code `0` (`OK`):

```bash
python3 tools/check_vault.py --root ../my-study-vault
```

---

## Step 3: Load Skills Into Your AI Tool

### Option A: Claude Code
Enter your private vault and pass `dist/claude-code` via `--plugin-dir`:

```bash
cd ../my-study-vault
claude --plugin-dir ../study-stack/dist/claude-code
```

Claude Code prefixes plugin commands with the plugin name; invoke **`/study-stack:study-mode`** in chat.

### Option B: Cursor
Load `study-stack/dist/cursor` as a local Cursor plugin (contains `.cursor-plugin/plugin.json`, skills, tools, and templates), open `my-study-vault`, and invoke **`/study-mode`**.

### Option C: Codex / Antigravity / OpenCode
Symlink `dist/universal/skills` into `.agents/skills` inside your vault (or into your global skills directory):

```bash
mkdir -p ../my-study-vault/.agents
ln -s "$(pwd)/dist/universal/skills" ../my-study-vault/.agents/skills
```

Open `my-study-vault` in Codex or Antigravity and start prompts with **`/study-mode`**.

### Option D: Tencent WorkBuddy / CodeBuddy (Self-Contained Single-Skill Bundle)
WorkBuddy works best with a single self-contained skill folder (`SKILL.md` + `scripts/` + `references/` + `assets/`) so only one entry skill loads into context and no separate repo clone is needed at runtime.

1. **GUI ZIP upload (easiest to share with non-CLI learners)**:
   `npm run build:harnesses` already builds `dist/study-stack-workbuddy.zip` (or regenerate it alone via `npm run pack:workbuddy`). Upload that `.zip` in WorkBuddy's Skills / Experts panel (`上传本地技能` / Import Skill)—recipients who receive the built `.zip` directly do not need any CLI steps. If a WorkBuddy version requires `SKILL.md` directly at the ZIP root rather than inside `study-stack/`, pack with `--flat`: `python3 scripts/pack_workbuddy.py --flat`.
2. **Local skills directory install**:
   Copy or symlink `dist/workbuddy/study-stack` into your WorkBuddy/CodeBuddy global or project skills folder (for example `~/.workbuddy/skills/study-stack`, `~/.codebuddy/skills/study-stack`, or `<my-study-vault>/.codebuddy/skills/study-stack`).

Open `my-study-vault` in WorkBuddy and invoke the **`study-stack`** skill in plain language (e.g., *"Use study-stack to run a 3-minute micro-probe on the Mean Value Theorem"*). All Python validators (`<skill-dir>/scripts/*.py`) and HTML/config templates (`assets/templates/`) resolve automatically from inside the skill folder.

In multi-skill hosts (Claude Code, Cursor, Codex, Antigravity), only `study-mode` appears in the slash menu while the 10 leaf skills and 12 principles load on demand, calling validators from `dist/<target>/tools/` or `study-stack/tools/`. In WorkBuddy, only the single `study-stack` skill registers, loading everything on demand from its bundled `references/` and `<skill-dir>/scripts/`.

---

## Step 4: Run Your First Session

Inside `my-study-vault`, try one of these prompts *(in WorkBuddy, replace `/study-mode` with plain language such as *"Use the study-stack skill to..."*)*:

1. **New topic probe (`new-topic` playbook → `micro-probe`)**
   > `/study-mode` I'm starting the Mean Value Theorem today. Run a 3-minute check first so we skip the basics I already know.
2. **Concept micro-lesson (`explain-concept` playbook → `micro-lesson` + `review-material`)**
   > `/study-mode` I keep mixing up the circumradius and inradius of a right triangle. Build a single-page interactive HTML lesson with a Step-0 prediction gate and angle slider.
3. **Session wrap-up (`finish-session` playbook → `study-finish`)**
   > `/study-mode` Reconcile today's unhinted attempts into `weakness-ledger.md`, run `check_vault.py`, and generate `board.html`.

When a prompt runs, the AI executes three steps in order:
1. Copies the matching playbook's numbered steps verbatim into its task list, marking any inapplicable step as `skip: <reason>` rather than dropping it silently.
2. Builds `.html` lessons or `.md` flashcards, runs `build_lecture.py`, `check_svg.py`, and `check_cards.py`, and dispatches independent review.
3. Updates `weakness-ledger.md`, runs `check_vault.py` and `build_board.py`, and writes a 4-part closing receipt (mastery changes, delivered files, unverified items, and next session's #1 action).

Next: [Chapter 2 — How Skills Work Together in a Real Study Week](02-anti-fluency-loop.md)

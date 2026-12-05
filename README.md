# StudyStack `v0.2.1`

**An anti-fluency-illusion AI learning operating system.**

> *"Generation is no longer the bottleneck in AI tutoring—verifying real mastery is."*

[中文说明 (README.zh-CN.md)](README.zh-CN.md) · [Human Guide](docs/guide/README.md) · [中文使用指南](docs/guide/README.zh-CN.md) · [Interactive v4 Lesson Demo](examples/demo-lecture-right-triangle-circles.html) · [Changelog](CHANGELOG.md)

---

## Why StudyStack Exists

Most AI tutoring prompts trap learners in one of two failures:

1. **Smooth explanations create fluency illusion** — reading a fluent AI answer feels like understanding, yet delayed test performance drops when the tool disappears (Deslauriers et al., 2019; Bastani et al., 2024).
2. **Endless Socratic chains spoon-feed the route** — leading micro-questions subtly hand the learner every auxiliary line and modeling choice while pretending they solved it independently.

**StudyStack** replaces chatty tutoring prompts with an auditable, evidence-first learning OS inspired by Lauren Tan's (`@poteto`) `pstack` agent architecture and battle-tested across multi-subject study:

- **Single Hub Router (`/study-mode`) + Zero Context Bloat**: Leaf skills and atomic pedagogical principles set `disable-model-invocation: true`, staying out of the system prompt until routed.
- **Playbooks with Verbatim Todo Bootstrapping**: Every workflow copies its steps verbatim into the agent's task list; any skipped step must be logged explicitly as `skip: <reason>`.
- **The Four Anti-Fluency Engines**:
  1. **3-Minute Visual Micro-Probe** (`micro-probe`) — probe 3–5 building blocks + boundary counterexamples before lecturing; skip what you already know.
  2. **First-Break 3-Way Triage** (`diagnose-work`) — inspect raw work / high-res crops, isolate the *first* invalid step, route to flashcards / slip observation / coarse weakness ID, and cap the Active Focus Pool (`<=5` total, `<=2` per subject).
  3. **Interactive Single-Point Micro-Lessons (`lecture-v4`)** (`micro-lesson`) — offline single-file HTML featuring a **Step-0 Predict-Before-Reveal Gate**, **Visual Strip before Algebra**, **Boundary-Breaking Slider Labs** (with static print fallback), **Faded Half-Step Transition**, and **Blank Dot-Grid Transfer Checks**.
  4. **Dual-Track 0–5 Mastery Graduation** (`study-finish`) — 90-second first-break drills can ice-break `1/5 -> 3/5`, but `4/5` graduation requires unhinted full-task execution (or verified FIRe transfer) across distinct days.
- **Trust Pyramid Validators (`tools/`)**: Zero-dependency Python standard-library linters (`check_vault.py`, `build_lecture.py`, `read_vault.py`, `init_vault.py`) enforce WIP caps, rest days, blank student answer boxes, and anti-spoiler invariants mechanically.
- **Two Modes Built In**: Works identically for **Independent Self-Learners** (`mode: "self"`) and **K-12 Parents / Tutors** (`mode: "companion"`). Personal data stays in your private vault—never mixed into public skills.

---

## Quickstart (5 Minutes)

### 1. Open the Flagship Interactive Lesson Demo
Open [`examples/demo-lecture-right-triangle-circles.html`](examples/demo-lecture-right-triangle-circles.html) directly in any browser (zero server, zero internet required). Try:
- Picking a wrong prediction at Step 0 to see targeted misconception feedback before unlocking Step 1.
- Stepping through the visual tangent-bar alignment.
- Dragging the **∠C angle slider** off `90°` to watch the formula `(a + b − c) / 2` visibly break as the corner square deforms into a kite.

### 2. Initialize Your Private Learner Vault
```bash
# Self-learner example (Calculus + Python Systems, Sunday rest day)
python3 tools/init_vault.py --root ../my-study-vault --mode self \
  --subjects "calculus:Calculus,python-systems:Python Systems" --rest-weekdays 6

# K-12 companion example (Maths + Physics, Friday rest day)
python3 tools/init_vault.py --root ../family-study-vault --mode companion \
  --subjects "maths:Mathematics,physics:Physics" --rest-weekdays 4

# Verify your vault with the deterministic linter
python3 tools/check_vault.py --root ../my-study-vault
```

### 3. Install Skills Into Your Agent Harness
Clone the repository or install directly from `junxi-lab/study-stack`:

```bash
git clone https://github.com/junxi-lab/study-stack.git
cd study-stack
npm run build:harnesses
```

- **Claude Code**: install self-contained `dist/claude-code/` as a plugin (includes `skills/`, `agents/`, `tools/`, `templates/`) and invoke `/study-stack:study-mode`.
- **Cursor**: load self-contained `dist/cursor/` (`.cursor-plugin/plugin.json`) and invoke `/study-mode`.
- **Codex / Antigravity / OpenCode**: load self-contained `dist/universal/` (or install the skills-only tree via `npx skills add junxi-lab/study-stack` and keep a local clone for `tools/` + `templates/`).

---

## Architecture Overview

```text
study-stack/
├── skills/
│   ├── study-mode/               # Single always-loaded hub router + 8 task playbooks
│   ├── setup-study/              # Vault & study.config.json wizard
│   ├── micro-probe/              # 3-minute route-selection micro-probe
│   ├── diagnose-work/            # Raw crop visual audit & First-Break 3-way triage
│   ├── micro-lesson/             # Single-point Lecture v4 interactive HTML builder
│   ├── drill-and-verify/         # 90s flash drills, 15m pocket sheets & graduation exams
│   ├── memory-cards/             # Atomic FSRS flashcards (Anki TSV / CSV / Markdown / Xiyu)
│   ├── review-material/          # Deterministic lint + visual QA + independent review
│   ├── study-finish/             # 0-5 mastery reconciliation, FIRe credit & board refresh
│   ├── study-correct/            # Trust Pyramid self-correction & weekly vault meditation
│   └── principles/               # 12 atomic pedagogical principles (cited in receipts)
├── agents/study-reviewer.md      # Independent read-only material & visual reviewer
├── templates/
│   ├── study.config.json         # Universal self / companion configuration schema
│   └── lecture-v4/               # Offline CSS + bilingual JS + semantic HTML skeleton
├── tools/                        # Zero-dependency Python stdlib toolchain
│   ├── init_vault.py             # Scaffold private learner vault
│   ├── check_vault.py            # Config-driven deterministic vault linter
│   ├── read_vault.py             # Context-safe outline/section/item/HTML locator
│   ├── build_lecture.py          # Single-file HTML assembler + anti-spoiler linter
│   ├── print_lecture.py          # Headless Chrome DOM-expanded A4 PDF printer
│   ├── figlib.py                 # Programmatic step-aware SVG geometry & label avoidance
│   ├── check_svg.py              # Step-aware SVG overlap / clipping / transform= linter
│   ├── check_cards.py            # Flashcard quality linter + Anki/CSV/Markdown/Xiyu exporter
│   └── build_board.py            # Offline single-file visual dashboard (board.html)
├── scripts/generate-harness-trees.mjs  # Compiles canonical skills/ -> dist/{universal,claude-code,cursor}
├── examples/                     # Runnable self-learner vault + board.html + v4 demo
├── docs/guide/                   # Bilingual human curriculum (EN + ZH)
└── tests/                        # Automated unittest suite
```

---

## Run All Checks Locally

```bash
npm test
```

This runs the Python unit test suite (`tests/`), lints the runnable example vault (`examples/self-learner-vault/`), and verifies zero drift across compiled multi-harness outputs (`dist/`).

---

## Privacy & License

- **Strict Vault Separation**: Never commit personal exam photos, real student names, or scores into `study-stack`. Keep your learner vault in a separate private folder/repo that consumes `study-stack`.
- **License**: [MIT](LICENSE).

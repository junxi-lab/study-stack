---
name: drill-and-verify
description: Author dual-track printable or digital verification sheets — 90-second first-break flash drills, 15-minute half-page pocket sheets, and controlled full-task graduation exams.
disable-model-invocation: true
---

# Dual-Track Drills, Pocket Sheets & Graduation Exams

Separate **fast ice-breaking** (`1/5 -> 3/5`) from **full-task graduation** (`3/5 -> 4/5`) so learners build momentum without fake mastery.

## 1. Choose the Right Track

| Track | Eligible Items | Max Mastery Credit | Time Budget |
|---|---|---|---|
| **90-Second First-Break Flash Drill** | Route selection, geometric construction, circuit/apparatus recognition, structural classification (`1/5`–`2/5`) | Caps strictly at `3/5` (never graduates alone) | `<=90 s` / item (3 items = 5 min) |
| **15-Minute Half-Page Pocket Sheet** | Batch-printed weekly (A-zone: 2–3 flash drills; B-zone: 1 screen-free, non-calculator paper micro-item) | Caps strictly at `3/5`; zero debt if unfinished | `<=15 min` total |
| **Controlled Full-Task Graduation** | `3/5` near-graduation items AND all flash-banned skills | Eligible for `4/5` graduation (when >=2nd unhinted pass on a distinct date >=2 days post-lesson) | `<=20 min` regular sheet |

### Flash-Drill Ban List (Must Use Full Tasks)
Never put any of these into 90-second flash drills: multi-step algebraic simplification, signed/precision (`s.f.`/unit) calculations, root filtering, exhaustive enumeration tables, complete lab observations, full proof chains, or free-writing grammar.

## 2. Print & Anti-Spoiler Specification

1. **B&W Body + Sparse Accent**: pure black body text on pure white paper, sparse accent headers/numbers only; grayscale-legible diagrams.
2. **Blank or Dot-Grid Answer Space Only**: no lined blanks, no placeholder prompts, no model names in titles, and no pre-drawn auxiliary lines.
3. **Lightweight Sanity Checks (A/B/C)**:
   - Print a `<=10 s` verification cue only when a ready-made substitution/atom-count check exists *and* does not reveal the tested method.
   - Never ask learners to "re-solve from scratch" or print verification cues on 3-minute probes or 90-second flash drills.
4. **Pocket Sheet Honesty Box**: include `[ ] No notes  [ ] No help  [ ] Uninterrupted · Zone A ___min / Zone B ___min`. Unfinished pocket sheets roll forward without consuming evening budget.
5. **Separate Student & Answer Keys**: never inline teacher solutions beside student questions. For interactive lessons requested on paper, run:
   ```bash
   python3 <study-stack>/tools/print_lecture.py <lesson.html> --png /tmp/preview
   ```
   Inspect every rendered page before handoff.

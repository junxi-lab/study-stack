---
name: micro-probe
description: Build and score a 3-minute visual route-selection micro-probe (3-5 building blocks + boundary counterexamples) before lecturing a new topic.
disable-model-invocation: true
---

# 3-Minute Visual Route-Selection Micro-Probe

Never waste 30 minutes on a giant placement test or lecture concepts the learner already grasps. Probe the core mental models in 3 minutes first.

## 1. Prerequisites Check (Zero Blind-Vocabulary Testing)

- If the topic involves a second language, exam command words (e.g., `state` vs. `explain` vs. `show that`), or new symbols, deliver concise definition flashcards *before* running the probe.
- If the learner runs overlapping tracks (e.g., local curriculum + IGCSE/AP/IB), classify subtopics first:
  - **A (Covered)**: skip conceptual re-lecture; bridge vocabulary & exam conventions only.
  - **B (Partial)**: probe and micro-teach only the delta.
  - **C (Net-new)**: full probe and lesson loop.

## 2. Author the Micro-Probe

Decompose the topic into **3–5 atomic building blocks**. For each block:

1. Give a **clean, unlabeled figure or crisp scenario** (zero pre-drawn auxiliary lines, zero model names in headers).
2. Ask **one route-selection question** answerable in **<=45 seconds**: only the first step, governing relationship, or modeling choice—skip final arithmetic.
3. Attach **one boundary/counterexample prompt** (e.g., *"Change one condition so this rule stops working—what breaks?"*) to catch rote pattern-matching.
4. Keep answer inputs completely blank (no placeholder hints, no suggested answers).

## 3. Score & Route Outcomes

| Probe Outcome | Action |
|---|---|
| **Fast Pass** (route + rationale + boundary all right) | Log *"Prior route verified (mixed transfer pending)"* in `<subject>/ledger.md`. **Skip conceptual lecture and do not open a weakness item.** Keep premise flashcards and test later in mixed review. |
| **Blocked, Lucky Guess without Rationale, or Missed Boundary** | Create flashcards for missing definitions/conditions immediately. Open a weakness item (`0/5` or `1/5`) in `weakness-ledger.md` and queue one 5–10 minute single-point lesson (`skills/micro-lesson/SKILL.md`) for the highest-leverage blocker. |

## 4. Verification Gate

- Newly authored figures or HTML probes must pass deterministic checks (`tools/build_lecture.py --check` if HTML) and independent read-only review (`agents/study-reviewer.md`) before delivery. Reused verified textbook/prior problems skip text re-review.

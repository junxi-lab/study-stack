---
name: micro-probe
description: Build and score a 3-minute visual route-selection micro-probe (3-5 building blocks + boundary counterexamples) before lecturing a new topic.
disable-model-invocation: true
---

# 3-Minute Visual Route-Selection Micro-Probe

Never waste 30 minutes on a giant placement test or lecture concepts the learner already grasps. Probe the core mental models in 3 minutes first.

## 1. Prerequisites Check (Zero Blind-Vocabulary Testing)

- Clear language barriers with neutral translations. If the definition or symbol meaning is itself being tested, withhold it until the attempt or mark the attempt assisted.
- A (covered), B (partial) and C (new) describe curricula only. For A, sample familiar content first. For B, include both the prerequisite and the delta. For C, start from an accessible situation. For all three, skip a specific foundation only on an independent route, rationale and boundary in the current probe or matching prior work. Contradictory recent evidence reopens that block.

## 2. Author the Micro-Probe

Decompose the topic into **3–5 atomic building blocks**. For each block:

1. Give a **clean, unlabeled figure or crisp scenario** (zero pre-drawn auxiliary lines, zero model names in headers).
2. Ask **one route-selection question** answerable in **<=45 seconds**: only the first step, governing relationship, or modeling choice—skip final arithmetic.
3. Attach **one boundary/counterexample prompt** (e.g., *"Change one condition so this rule stops working—what breaks?"*) to catch rote pattern-matching.
4. Keep answer inputs completely blank (no placeholder hints, no suggested answers).

## 3. Score & Route Outcomes

Return evidence per block. A probe never creates a weakness, changes a grade or triggers automatic card creation. End a probe-only request here. For instruction pass the following event to skills/new-lesson/SKILL.md.

| Observation | Event and next step |
|---|---|
| Not administered or no reply | untested or probe-sent. Wait for the original attempt. |
| Independent route, rationale and boundary all correct | route-pass. Skip only this foundation and verify later in mixed practice. |
| Blocked, unsure, guessed, prompted or missed the condition | probe-miss. Teach the missing link first, even for A. |

Use the original evidence when a probe is incomplete. Ask only for the missing part. Only a later, fresh, unaided failure after teaching can enter skills/diagnose-work/SKILL.md for weakness review. Reuse an existing item when appropriate.

## 4. Verification Gate

- Newly authored figures or HTML probes must pass deterministic checks (`tools/build_lecture.py --check` if HTML) and independent read-only review (`agents/study-reviewer.md`) before delivery. Reused verified textbook/prior problems skip text re-review.

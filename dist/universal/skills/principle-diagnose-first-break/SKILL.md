---
name: principle-diagnose-first-break
description: Trace each error along its causal chain to the first invalid step; never bloat ledgers with downstream collateral or proven slips.
disable-model-invocation: true
---

# Principle: Diagnose the First Break

Multi-step problems fail in cascades. Logging every wrong downstream line buries the true bottleneck under noise.

## Rules

1. Eliminate author/diagram/key mistakes first—never log a defective prompt as a learner gap.
2. Walk from the last valid step to the **first invalid step (First Break)**.
3. Mark downstream steps blocked by that break (or mechanically carrying a wrong intermediate number with valid method) as *blocked/untested*.
4. Keep proven high-load slips in raw session logs; only open or merge a weakness ID for systemic conceptual, modeling, or execution gaps.

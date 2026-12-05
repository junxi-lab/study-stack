# Weakness Ledger

> Single source of truth for active bottlenecks (WIP cap: <= 5 total, <= 2 per subject; rest day: Sunday). Raw logs stay in `<subject>/log.md`.

## Rubric (0-5)

| Level | Evidence Standard |
|---|---|
| `unlocated` | Blank or process-less miss; ask 1-2 neutral cues on a clean figure |
| `0/5` | Core concept or symbol not recognized |
| `1/5` | First unhinted attempt fails or only fixed verbatim after example |
| `2/5` | Completed with guidance/hints or same-day right after lesson |
| `3/5` | 1 verified unhinted pass (fresh variant, 90s flash drill, or FIRe) |
| `4/5` | Graduated: >=2 unhinted passes on distinct dates (>=1 full task/FIRe); move below |
| `5/5` | Retained cleanly on delayed spiral check >=14 days after 4/5 |

## Active Focus Pool (Cap 5, <= 2 per subject)

| Slot | Subject | Skill | Level | Next Action & Channel | Target Date |
|---|---|---|---|---|---|
| Focus 1 | Calculus | [#2 Verify continuity and differentiability before applying Mean Value Theorem](#w02) | `1/5` | Boundary-lab micro-lesson + fresh piecewise transfer check | `2026-12-08` |
| Focus 2 | Python Systems | [#4 Isolate mutable default arguments across recursive calls](#w04) | `2/5` | Unhinted fresh debugging task (full runnable test) | `2026-12-09` |

## Calculus

| ID | Target Skill | Level | Latest Evidence & Source | Next Verification |
|---|---|---|---|---|
| 2 | <a id="w02"></a>**Verify continuity and differentiability before applying Mean Value Theorem** | `1/5` | 2026-12-04 missed cusp at x=0, [ledger](calculus/ledger.md#mvt-probe-1204) | Piecewise transfer check |
| 3 | <a id="w03"></a>**Choose u-substitution vs. integration by parts from integrand structure** | `3/5` | 2026-12-03 passed 90s route-selection flash drill 3/3, [log](calculus/log.md) | 1 full unhinted integral set (no flash graduation) |

## Python Systems

| ID | Target Skill | Level | Latest Evidence & Source | Next Verification |
|---|---|---|---|---|
| 4 | <a id="w04"></a>**Isolate mutable default arguments across recursive calls** | `2/5` | 2026-12-05 fixed after guided lesson, [ledger](python-systems/ledger.md#mut-def-1205) | Delayed unhinted bugfix >=2 days later |

## Closed or Merged

| ID | Target Skill | Level at Close | Graduated Date or Merged Into | Evidence |
|---|---|---|---|---|
| 1 | <a id="w01"></a>**Apply chain rule to nested composite functions without dropping inner factor** | `4/5` | `2026-12-02` | 2 unhinted full passes on 11-29 & 12-02, [log](calculus/log.md) |
| 5 | <a id="w05"></a>**Catch shared list reference bugs in default function parameters** | `1/5` | `merged -> #4` | Same root cause as #4, [ledger](python-systems/ledger.md#mut-def-1205) |

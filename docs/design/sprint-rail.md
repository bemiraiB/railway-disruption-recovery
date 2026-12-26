# SPRINT-Rail

*   **Status:** built and tested; the method is frozen since 25 December 2026
*   **Decisions:** [ADR-0011](../adr/0011-safe-mix-recovery.md), [ADR-0012](../adr/0012-handover-to-order-search.md)
*   **Results:** [final test](../results/2026-12-25-sprint-rail/index.md), [all tests](../results/index.md)

SPRINT-Rail repairs a timetable after a breakdown within seconds. In code and in results up to
25 December its route-repair part is called **safe-mix**.

## Stages

```mermaid
flowchart LR
    A[Safe plan<br/>keep routes and order] --> B[Safe-mix<br/>new routes, safe path as fallback]
    B --> C[MAPF-LNS<br/>in short windows]
    C -->|gain of a window under 0.5 %,<br/>or 70 % of the time used| D[Train-order search]
    D --> E[Best valid plan]
```

| Stage | What it changes | Design | Simulator code | DISPLIB code |
|---|---|---|---|---|
| Safe plan | times only | [test bench](../explanation/test-bench.md) | `delay_propagation` | `schedule`, `problem` |
| Safe-mix | routes of late and clashing trains | [safe-mix](safe-mix.md) | `recovery/` | `mix`, `collisions` |
| MAPF-LNS | routes of small groups | [parity](../explanation/mapf-lns-parity.md) | `lns_loop` | `lns` |
| Handover | when to stop route repair | below | `adapters/lns/handover.py` | `handover.hpp` |
| Order search | who goes first | [order search](train-order-search.md) | `ordering/` | `order_search` |

## Handover

Route repair runs in windows of 5 % of the budget. It ends when a window removes less than 0.5 % of
the lateness that can still be avoided, or when only the last 30 % of the budget is left. The order search gets
the rest. The rule does not depend on the route repair, so the rivals can use it too.

| Setting (`HandoverSettings`) | Value | Meaning |
|---|---|---|
| `window_share` | 0.05 | length of one window, share of the budget |
| `least_gain` | 0.005 | a window that gains less ends route repair |
| `kept_share` | 0.3 | share always kept for the order search |

## Guarantees

1.  There is a valid plan at every moment: each stage starts from the best valid plan and only replaces
    it by a valid one that is not worse. The argument for safe-mix is in [its design](safe-mix.md).
2.  Every plan is checked again by code that shares nothing with the solver.

There is no guarantee about how good the plan is.

## What is known and what is ours

No part is claimed as new. Pushing, falling back to a safe route and repeating are published for
robots (MD-PIBT, arXiv 2603.23405; PUSH, 2608.06702; EPIBT, 2511.09193; Compass, 2612.11549); order search is standard
in train rescheduling (Corman et al., 2010). This project's work is putting them together for trains with a
timetable, and testing the result with rules fixed in advance.

## What the tests support

| Statement | Evidence |
|---|---|
| On 9 Indian lines it leaves 3.2 to 4.8 % less lateness than each rival without an order search | average per line; by total minutes 1.6 to 2.8 % |
| Rivals that get the same order search tie with it or do about 1 % better on those lines | same test |
| In the simulator the order search makes it 1.5 % (200 trains) and 4.4 % (400 trains) worse | the simulator rule failed |
| Against a model of published priority rules it leaves about a third less lateness, almost all on goods trains | [26 December](../results/2026-12-26-controller-rules/index.md) |

It has not been compared with real controllers or with Indian Railways, so nothing can be said about that.

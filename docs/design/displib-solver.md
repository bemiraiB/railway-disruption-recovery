# The DISPLIB solver

*   **Status:** built; frozen with the [final test](../results/2026-12-25-sprint-rail/index.md) of 25 December 2026
*   **Decision:** [ADR-0014](../adr/0014-separate-displib-solver.md)
*   **Code and commands:** `solvers/displib/` and its README

## Purpose

Flatland networks are generated. [DISPLIB](https://displib.github.io/) publishes real dispatching problems
from railway companies in one JSON format, and our Indian lines are written in the same format. This program runs
the same methods on both.

## Structure

```mermaid
flowchart LR
    json[(case.json)] --> convert[convert.py<br/>refuses unsupported cases] --> txt[(case.txt)] --> main[main.cpp]
    main --> first[pricing, mix, collisions, push<br/>first plan]
    first --> lns[lns<br/>MAPF-LNS] --> order[order_search]
    first & lns --> route[route_search]
    route --> occupancy[occupancy<br/>who holds which track when]
    order --> schedule[schedule<br/>score, exact hand-over, output] --> plan[(plan.json)]
    plan --> check[independent plan check]
```

## Methods

| `method=` | What it is |
|---|---|
| `mix` | safe-mix, the route repair of SPRINT-Rail |
| `lns` | MAPF-LNS from the safe plan |
| `lns2` | the MAPF-LNS2 rules, then MAPF-LNS |
| `push` | PUSH adapted to trains |
| `arp` | prices (MAPF-ARP) with clash repair |

`order=` keeps a share of the time for the train-order search; `switch=0.005` turns on the
[handover rule](sprint-rail.md#handover). All options are listed at the top of `main.cpp`.

## Limits

*   At most one track per step, the same release time everywhere, and a score of seconds late at the exit. `convert.py`
    refuses anything else, so the `smi` and `swi` cases cannot be run.
*   The program reads one case and uses one core.

## Checks

`tests/test_solver.py` has 12 tests on tiny cases with known answers and on random lines. They cover waiting,
head-on trains, side tracks, late departures, release times, the order search against a full recalculation, the rivals
and the handover. Each plan goes through a plan check that shares no code with the solver.

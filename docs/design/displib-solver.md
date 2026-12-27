# The DISPLIB solver

*   **Status:** built; frozen with the [train-priority test](../results/2026-12-26-train-priority/index.md) of 26 December 2026. The files of
    the test of 25 December are in the git history
*   **Decisions:** [ADR-0014](../adr/0014-separate-displib-solver.md), [ADR-0015](../adr/0015-weighted-lateness-for-train-priority.md),
    [ADR-0016](../adr/0016-variant-for-several-tracks.md)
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

## Train priority

`priority=config/india.priority classes=FILE` turns on weighted lateness; `chart=1` adds the start plan by class.

| Layer | Part | Knows classes? |
|---|---|---|
| Settings | `config/india.priority`: class, weight, source of the order | yes |
| Policy | `priority.*`: reads and checks both files, sets the weight of each train | yes |
| Model | `problem.hpp`, `schedule.*`: the score | only a number per train |
| Searches | `mix`, `lns`, `push`, `order_search` | only a number per train |

No search includes `priority.hpp`. A wrong file stops the program with the reason. Without a file all weights are 1.

## Variant for several tracks per step

The Siemens (`smi`) and Swiss (`swi`) cases hold several tracks in one step, have a release time per use and, for `swi`, scores on the way. A
variant in `research/2026-12-26-displib-benchmark/multi/` runs SPRINT-Rail on them with the same steps and settings. For `swi` it also makes a first order that
respects tracks held from the start, and tries again if the first plan is not ready.

## Limits

*   At most one track per step, the same release time everywhere, and a score of seconds late at the exit. `convert.py`
    refuses anything else; the `smi` and `swi` cases need the variant above.
*   The program reads one case and uses one core.

## Checks

`tests/test_solver.py` has 12 tests on tiny cases with known answers and on random lines. They cover waiting,
head-on trains, side tracks, late departures, release times, the order search against a full recalculation, the rivals
and the handover. `tests/test_priority.py` has 5 more for train priority: who goes first, valid plans with every method, equal weights change
nothing, and wrong files are refused. Each plan goes through a plan check that shares no code with the solver.

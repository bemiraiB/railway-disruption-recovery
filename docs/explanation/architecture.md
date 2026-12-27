# Architecture

This page follows the [arc42](https://arc42.org/overview) outline; the diagrams follow the
[C4 model](https://c4model.com/), where each level zooms into one box of the level above. Reasons
for the main choices are in the [decision records](../adr/README.md).

## 1. Goals and constraints

The system answers one kind of question: after a train breaks down, which method leaves the least
lateness within a few seconds of computing time? So it is a research bench, not a control system,
and nothing here has been used on a real railway.

| Quality goal | What it means here | How it is checked |
|---|---|---|
| Valid plans | no two trains in the same place, no impossible move | an independent check of every plan |
| Fair comparison | same problems, cores, time and route search for every method | one runner for all methods |
| Honest results | the pass rule is written before the runs, failures are published | frozen rules with SHA-256 hashes |
| Repeatable runs | the same seed and iteration limit give the same plan | golden tests, `run_info.json` |
| Easy to change | a new method touches one module and one config | layers, small files, strict types |

**Constraints.** One CPU core per run and budgets of 1 to 60 s. MAPF-LNS and MAPF-LNS2 are licensed for
non-commercial use only, so they stay in their own submodules. Several data sources may not be
republished; see [data and licences](data-and-licences.md).

## 2. System context (C4 level 1)

```mermaid
flowchart TB
    researcher([Researcher]) -->|configs, commands| system[Railway disruption recovery]
    system -->|results, reports, figures| researcher
    system -->|networks, simulation| flatland[(Flatland 3 simulator)]
    displib[(DISPLIB<br/>public railway cases)] -->|cases, plan check| system
    movingai[(MovingAI<br/>MAPF benchmark)] -->|maps| system
    india[(Public data on<br/>Indian lines)] -->|stations, tracks, timetable| system
    system -->|optional run logs| mlflow[(MLflow file store)]
    system -->|optional large runs| cloud[(Google Compute Engine VM)]
```

## 3. Containers (C4 level 2)

Two solvers share the method but no code. The simulator solver moves trains cell by cell and step by
step; the DISPLIB solver works with seconds and track sections
([ADR-0014](../adr/0014-separate-displib-solver.md)).

```mermaid
flowchart LR
    subgraph sim[Simulator bench]
      cli[rail-recovery CLI and scripts/<br/>Python] --> experiments[experiments<br/>pipelines and statistics]
      experiments --> core[core<br/>pure Python + NumPy]
      experiments --> adapters[adapters]
      adapters --> core
      adapters --> cpp[_lns_core<br/>C++17 via pybind11]
      adapters -. optional .-> orig[_mapf_lns<br/>original first-plan solvers,<br/>non-commercial]
    end
    subgraph pub[Railway-data bench]
      scripts[solvers/displib/scripts<br/>Python] --> solve[solve<br/>C++20 program]
      once[research/<br/>one-off scripts] --> solve
    end
    adapters --> flatland[(Flatland 3)]
    experiments --> files[(docs/results<br/>rules, runs, verdicts)]
    scripts --> files
```

| Container | Folder | Holds |
|---|---|---|
| `core` | `src/rail_recovery/core` | settings, controllers, features, metrics, plan check; no simulator, no C++ |
| `adapters` | `src/rail_recovery/adapters` | the only code that touches Flatland and the C++ module |
| `experiments` | `src/rail_recovery/experiments` | sweeps, labels, training, evaluation, parity, pricing and recovery tests |
| `_lns_core` | `cpp/` | the simulator solver |
| `solve` | `solvers/displib/` | the solver for DISPLIB cases and the Indian lines |
| one-off scripts | `research/` | analyses kept exactly as they ran |

## 4. Components (C4 level 3)

### The simulator solver, `_lns_core`

```mermaid
flowchart TB
    session[LnsSession<br/>holds the best valid plan] --> propagation[delay_propagation<br/>safe plan]
    session --> lns[lns_loop + neighbourhood*<br/>MAPF-LNS]
    session --> recovery[recovery/<br/>safe-mix and rivals]
    session --> pricing[pricing/<br/>MAPF-ARP]
    session --> ordering[ordering/<br/>train-order search]
    recovery --> interval[pricing/interval_search<br/>route search over free intervals]
    pricing --> interval
    lns --> astar[space_time_astar or<br/>interval_search]
    session --> table[reservation_table<br/>refuses a clashing plan]
```

### The learned controller in `core`

```mermaid
flowchart TB
    episode[episode.run_episode<br/>clock, epochs, scoring] --> port[session.SearchSession<br/>port]
    episode --> controller[policies.Controller]
    controller --> simple[Fixed, BudgetTable, Schedule,<br/>Thompson bandit]
    controller --> learned[Learned controller]
    learned --> features[features] --> observation[observation]
    learned --> model[model<br/>NumPy inference]
    port -. implemented by .-> real[adapters.lns.session]
    port -. implemented by .-> fake[tests.fakes.FakeSession]
```

The code level (C4 level 4) is the [reference](../reference/python-core.md), generated from docstrings.

## 5. What happens in one recovery run

```mermaid
sequenceDiagram
    participant R as recovery runner
    participant A as adapters.lns.recovery
    participant S as LnsSession (C++)
    participant P as core.plan_check
    R->>A: problem, settings, 10 s
    A->>S: safe plan (delay propagation)
    A->>S: safe-mix, several first mixes, repeated step
    loop windows of 5 % of the time
        A->>S: MAPF-LNS
        S-->>A: lateness left
    end
    Note over A: the last window gained under 0.5 %,<br/>or 70 % of the time is used
    A->>S: train-order search until time is up
    S-->>A: best plan
    A-->>R: plan and timings
    R->>P: check the plan independently
    R->>R: append one row to runs.csv
```

The session always holds a valid plan, so stopping at any moment is safe. The stages are described
in [SPRINT-Rail](../design/sprint-rail.md).

## 6. Deployment

| Where | What ran there |
|---|---|
| Windows 11 laptop (Intel Core Ultra 7 155H) | parity, Table 4, 40-train headroom |
| Linux cloud machines (one run per core) | tests of 22 to 27 December |
| Google Compute Engine, `infra/` and `scripts/cloud/` | full controller run of 20 December |
| GitHub Actions | lint, types, tests, both C++ builds, documentation |

## 7. Rules that hold everywhere

* **Layers import downwards only.** `core` never imports `adapters`, `experiments`, Flatland or the
  C++ module ([ADR-0002](../adr/0002-layered-architecture.md)); `tests/test_architecture.py` enforces it.
* **One clock.** Every method is timed from the same moment, first plan included.
* **Rules before runs.** A test's folder holds its pass rule, the hashes of the frozen code, every run
  and the verdict ([ADR-0013](../adr/0013-keep-evidence-as-it-ran.md)).
* **Small files.** At most 300 lines, with a Purpose / Inputs / Outputs / Example header
  ([ADR-0008](../adr/0008-engineering-guardrails.md)). Code kept as evidence is exempt.
* **Settings in YAML.** Unknown keys are refused.

## 8. Test architecture

```mermaid
flowchart TB
    a[21 experiments and 4 analyses,<br/>see the register] --> b[End to end: pipeline smoke test,<br/>Flatland replays repaired plans]
    b --> c[Golden: fixed seeds, fixed digests]
    c --> d[Component: solvers on tiny networks,<br/>random cases, full recalculation]
    d --> e[Unit: metrics, statistics, features, rules]
    f[Guards: layers, length, headers, types, docs] --- e
```

Every automated test is listed in the [test catalogue](../reference/automated-tests.md), every experiment in
the [register](../results/index.md).

## 9. Risks and known weak points

| Risk | State |
|---|---|
| The order search costs time in the simulator | open; the simulator rule failed on 25 December |
| Goods trains, signals and breakdowns on Indian lines are assumed | open; [better data](indian-railway-data.md) is listed |
| PUSH and MAPF-LNS2 are our own versions for trains | open; differences are listed in the [design](../design/safe-mix.md) |
| All simulator maps come from one generator | open |
| One golden test depends on the machine | known; it is skipped on GitHub's runners |
| Station tracks are changed more often than needed | open; the score doesn't count it |
| Train priority exists only in the DISPLIB solver | accepted ([ADR-0015](../adr/0015-weighted-lateness-for-train-priority.md)) |
| Two solvers can drift apart | accepted ([ADR-0014](../adr/0014-separate-displib-solver.md)) |

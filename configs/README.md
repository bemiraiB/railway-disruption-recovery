# Configs

YAML configuration files for scenarios and experiments. Keeping settings here, rather than in code, makes every run reproducible from its config file alone. Unknown keys are rejected, so a typo fails loudly.

| File | Purpose |
|---|---|
| `scenarios/baseline.yaml` | 40 trains on a 40 x 40 network with random breakdowns; used by the baseline sweep |
| `scenarios/smoke.yaml` | 8 trains on a 25 x 25 network; small and fast, for smoke runs and CI |
| `sweeps/baseline.yaml` | Group sizes 2 to 32, budgets 1 to 60 s, 50 scenarios |
| `sweeps/smoke.yaml` | Two group sizes, short budgets, 3 scenarios |
| `scenarios/large_*.yaml` | 200, 300 and 400 trains; `_polished` first improves the timetable |
| `headroom_v02/` | 40-train headroom check of 20 December |
| `parity/` | Comparison with the original MAPF-LNS program |
| `pricing/` | MAPF-ARP, its faster clash repair and the train-order search |
| `recovery/` | Recovery after breakdowns: safe-mix, its rivals, PUSH and the handover |
| `gates/`, `labels/`, `schedule/`, `evaluation/`, `pipeline/`, `trial/` | Stages of the learned controller |

Which config belongs to which test and result is listed in the
[register of experiments](../docs/results/index.md).

A **scenario config** says how scenarios are generated (network, timetable, breakdowns, which breakdown is the disruption, how the initial plan is made). It has no seed: the sweep supplies one per scenario.

A **sweep config** names a scenario config (path relative to the sweep file), how many scenarios and from which seed, the fixed policy (group sizes, neighbourhood rule, replanning order) and the time budgets.

See [the test bench](../docs/explanation/test-bench.md) for what each setting does.

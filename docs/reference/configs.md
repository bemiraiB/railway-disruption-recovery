# Configs

All settings live in YAML files under `configs/`. Paths inside a config are relative to that
file. Unknown keys are rejected.

| Folder | Stage | Used by |
|---|---|---|
| `scenarios/` | how scenarios are generated (network, trains, breakdowns) | every stage |
| `sweeps/` | fixed-action sweep (`baseline`, `train`, `smoke`) | `rail-recovery sweep` |
| `gates/` | Gates 0-1 (`dev`) and Gate 2 (`headroom`) | `gates`, `evaluate` |
| `labels/` | teacher walk (`train`) and DAgger round (`dagger`) | `labels` |
| `schedule/` | open-loop schedule fit | `fit-schedule` |
| `evaluation/` | held-out evaluation | `evaluate` |
| `pipeline/smoke/` | the whole pipeline in a minute | the smoke test |
| `trial/` | a one-hour version of the full pipeline | manual trial runs |

## Shared blocks

```yaml
scenario_config: ../scenarios/baseline.yaml   # which scenario generator
scenarios: {base_seed: 2000, count: 60, max_seed_attempts: 5}
workers: 6                                     # parallel processes
```

`scenarios.base_seed + i` is the seed of slot *i*; if that seed has no breakdown, the slot retries
with `seed + 100000`, up to `max_seed_attempts` times.

## Stage keys

| Key | Stages | Meaning |
|---|---|---|
| `budgets_seconds` / `time_budgets_seconds` | all | computation budgets |
| `epochs` | labels, schedule, evaluation | decision points per run (default 8) |
| `actions_file` | labels, schedule, evaluation | `actions.json` from the training sweep |
| `continuation_seeds` | labels, teacher | rollouts per action and state |
| `follow_teacher_probability` | labels | share of steps that follow the teacher |
| `model_dir` | labels (DAgger), evaluation | trained model folder |
| `methods` | evaluation | methods to compare (`best_fixed` is required) |
| `solver_seeds` | evaluation, gates | seeds per scenario |
| `oracle` | evaluation | also run the per-action grid for the hindsight oracle |
| `teacher` | evaluation | `{scenarios, budgets_seconds, continuation_seeds}` |
| `bandit_epochs` | evaluation | decision points for the bandit (default 16) |

Annotated examples are in the [contracts page](../design/budget-controller-contracts.md).

## Pricing check (`configs/pricing/`)

| Key | Meaning |
|---|---|
| `solver_seeds` | seeds per problem and method |
| `checkpoints` | times (s) at which the delay is recorded; a method skips those past its budget |
| `methods.<name>.engine` | `lns` (MAPF-LNS) or `arp` (adaptive resource pricing, then LNS) |
| `methods.<name>.budget`, `group_size` | seconds in total; LNS group size (default 8) |
| `methods.<name>.preset` | `paper` (the published method) or `trains` (with our additions) |
| other keys of an `arp` method | any field of `PricingSettings`, replacing the preset's value |

## Recovery check (`configs/recovery/`)

| Key | Meaning |
|---|---|
| `solver_seeds` | seeds per breakdown and method |
| `breakdowns.<name>` | `trains` that stop, for how many `steps`, `wait_steps` after the saved time (default 100) |
| `methods.<name>.method` | `safe_mix`, `priced_safe_mix`, `safe_plan` (MAPF-LNS alone), `collision_search` (MAPF-LNS2), `partial_replan` or `arp` |
| `methods.<name>.budget` | seconds in total, LNS included |
| `methods.<name>.handover` | fields of `HandoverSettings`, `{}` for the standard ones; left out: LNS runs until the end |
| other keys | any field of `RecoverySettings` (for `arp`: `PricedRepairSettings`) |

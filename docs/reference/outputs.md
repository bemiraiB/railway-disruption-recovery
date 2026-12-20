# Output files

Every stage writes `run_info.json`: time, git commit, CPU, Python and package versions, the
resolved config, and SHA-256 hashes of key files.

| File | Stage | Contents |
|---|---|---|
| `results.csv` | sweep | one row per scenario, action and budget: initial and final delay, iterations |
| `summary.csv` | sweep | mean, spread and median delay per action and budget |
| `anytime_curves.csv` | sweep | every improvement: time, iteration, delay |
| `budget_table.json` | sweep | best fixed action per budget (schema 1) |
| `actions.json` | sweep | `actions`, `base_by_budget`, `prior_rewards` |
| `labels.csv` | labels | `scenario_seed, budget_seconds, epoch, state_id, f_<feature>…, cost_<action>…, sem_<action>…, base_action, teacher_action, next_action` |
| `model.npz`, `model_card.json` | train | weights; features, actions, trained budgets, provenance |
| `training_report.json` | train | cross-validated regret of every candidate model |
| `schedule.json`, `schedule_fit.csv` | fit-schedule | best sequence per budget; every scored sequence |
| `noise.csv`, `orders.csv`, `gates.md` | gates | noise floor, order spread, verdict |
| `results.csv` | evaluate | one row per method, scenario, budget and seed |
| `summary.csv`, `comparisons.csv` | evaluate | mean delay; gains, bounds and p-values |
| `report.md`, `evaluation.png` | evaluate | the written result and its figure |

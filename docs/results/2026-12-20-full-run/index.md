# Full run, 20 December 2026

The full pipeline (`scripts/cloud/run_full_pipeline.sh`) on one c2d-highcpu-56 VM in
asia-south1 with 28 workers: 12:40 to 16:24 IST (3 h 45 min of compute, about 4 h of VM time).

- Training sweep: 60 scenarios (seeds 2000-2059).
- Labels: 180 rollout-teacher walks, then one DAgger round (1,760 labelled states in all).
- Model: ridge regression (alpha = 10) won cross-validation (offline regret 0.0184; MLP 0.0221).
- Evaluation: 50 unseen test scenarios (seeds 3000-3049), budgets 1, 5, 10, 30 and 60 s,
  3 solver seeds each. Full tables: [evaluation report](evaluation-report.md).

![Evaluation](evaluation.png)

## Result

**The primary endpoint is not met.** The learned controller does not beat the best fixed
setting at budgets under 30 s: mean gain -1.25 %, 95 % lower bound -3.46 %. None of the
per-budget differences is significant after Holm correction. At 30 and 60 s it falls back to
the best fixed setting (those budgets are outside its training range) and is non-inferior.

| method | gain under 30 s | 95 % lower bound |
|---|---|---|
| oracle (best fixed setting per scenario, hindsight) | +4.02 % | +2.65 % |
| teacher (rollouts, 10 scenarios) | +3.65 % | -0.22 % |
| learned | -1.25 % | -3.46 % |
| schedule (open-loop, fitted) | -1.66 % | -3.14 % |
| bandit, warm-started bandit | -3.9 %, -3.5 % | -6.0 %, -5.5 % |

## What it means

- **There is headroom.** The oracle and the rollout teacher beat the best fixed setting by about
  4 %, so adapting the settings per scenario and per moment can pay off.
- **The model does not capture it yet.** The best fixed setting is group size 16 at every budget.
  The controller often picks group size 8 or 32 instead, and those deviations cost more than
  they gain. With 1,760 labelled states, the 12 features do not separate the cases where
  deviating helps.
- **The one-hour trial overstated the gain** (+5.8 %). Its small sweep (20 scenarios) picked
  group size 2 as the best fixed setting at 1 s, a weak reference; the full sweep picks 16.
- Online adaptation (bandits) is clearly worse: one episode is too short to learn in.

## Next steps

1. Make deviating from the best fixed setting require a predicted gain above a margin
   (a conservative policy that defaults to the base action).
2. More labels and more DAgger rounds, and features that describe the conflict structure
   (for example how many trains share the most congested cells).
3. Train on, or clamp to, the long budgets as well, so 30 and 60 s use the model.

## Files

In this folder: the evaluation report and tables, the figure, the training report, the chosen
best fixed settings (`budget_table.json`), the fitted schedule (`schedule.json`) and the
trained controller (`model.npz`, `model_card.json`).

Everything else (label sets, per-run results, the training sweep and all logs) is in
`full-run-2026-12-20.tgz`, attached to the
[controller-v0.1.0 release](https://github.com/bemiraiB/railway-disruption-recovery/releases/tag/controller-v0.1.0).

| file | SHA-256 |
|---|---|
| `full-run-2026-12-20.tgz` | `d6c99dfaf9625ed365b9eb2048f7cd846bb5153f9f003f7d10c6b1a2a8d2a13b` |
| `results/labels/labels.csv` | `f5a84a3110af447cf578f4d1183ef51e8f8324eb185f1340ac65f961704492ae` |
| `results/labels-dagger/labels.csv` | `a920de96839f5bc97941095dd5e392b0b41de3235484bf021ece10a1360e322d` |
| `results/evaluation/results.csv` | `1cef4746c3b326ef4372cef9d6872898430ff3f4cda0642bffea9451c9243669` |
| `results/train-sweep/budget_table.json` | `9d8f4c00ff3bf7087b7976c7d9af0440186ff734a41a7598d00420f23e77c214` |
| `models/controller-v1/model.npz` | `c3cc5a676b1576fec62913c1d52fbb7ccba08ecc1f4b5f551b41dfa8a408e6db` |

Code: the run used commit `3bfe308` of `controller_0.1`. It was uploaded as a source archive
without git history, so `run_info.json` shows `git_commit: unknown`; later runs record it.
MLflow was added after this run, so it has no MLflow records.

# Train the controller

```bash
rail-recovery train --labels results/labels/labels.csv --output models/controller-v0
# after the DAgger round, train on both files:
rail-recovery train --labels results/labels/labels.csv results/labels-dagger/labels.csv \
  --output models/controller-v1
```

Training compares ridge models (three strengths) with a small two-layer network by grouped
5-fold cross-validation. Folds never split a scenario. The score is the **offline policy
regret**: how much worse, on average, the action each model would pick is than the best one.
The network is chosen only if it is at least 10 % better than the best ridge model.

Outputs: `model.npz` (weights), `model_card.json` (features, actions, trained budgets, labels
hash, git commit, CV score) and `training_report.json` (every candidate's score). The model runs
in plain NumPy, so a decision takes microseconds.

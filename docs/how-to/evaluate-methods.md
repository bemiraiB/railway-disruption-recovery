# Evaluate methods

```bash
rail-recovery evaluate --config configs/evaluation/test.yaml --output results/evaluation
```

Every method runs through the same episode loop on held-out test scenarios, at every budget
and solver seed. Jobs run in a shuffled order so no method always gets a warm or cold machine.

| Method | What it is |
|---|---|
| `best_fixed` | best single action per budget from the training sweep (the reference) |
| `schedule` | best fixed sequence of actions per budget, ignoring the search state |
| `bandit`, `bandit_warm` | online Thompson sampling, BALANCE-style; `warm` starts from sweep priors |
| `learned` | the trained controller |
| `oracle` | best single action per test scenario, chosen in hindsight (optimistic) |
| `teacher` | the rollout teacher itself, on a subset (expensive) |

`report.md` gives each method's per-scenario gain over `best_fixed` with a 95 % bootstrap lower
bound and Wilcoxon tests with Holm correction. **The primary result** is the pooled gain of
`learned` at the short budgets: it holds if the lower bound is above zero.

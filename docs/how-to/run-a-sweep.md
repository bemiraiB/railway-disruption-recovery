# Run a sweep

A sweep runs every fixed group size at every budget on a set of scenarios. It answers "which
single setting is best for each budget?" and produces the inputs of every later stage.

```bash
rail-recovery sweep --config configs/sweeps/train.yaml --output results/train-sweep --workers 6
```

| Option | Meaning |
|---|---|
| `--workers N` | parallel processes; one per fast core is a good default |
| `--num-scenarios N` | run fewer scenarios than the config says |
| `--group-sizes 4 8` | override the sizes |
| `--orders random most_delayed_first` | sweep several replanning orders |
| `--budgets 1 5` | override the budgets (seconds) |
| `--no-plot` | skip the figure |

Outputs in the output folder: `results.csv`, `summary.csv`, `anytime_curves.csv`,
`budget_table.json` (best fixed action per budget), `actions.json` (action space, base actions
and bandit priors), `sweep.png` and `run_info.json`. See [Output files](../reference/outputs.md).

!!! note "Splits"
    Development scenarios use seeds 1000-1049, training 2000-2059 and test 3000-3049. Never
    tune anything on test seeds.

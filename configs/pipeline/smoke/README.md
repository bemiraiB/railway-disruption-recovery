# Smoke pipeline

The whole controller pipeline on 2 small scenarios with 0.2 s budgets, in about a minute.
Run the stages in order from the repository root:

```bash
rail-recovery sweep --config configs/pipeline/smoke/sweep.yaml --output results/smoke-pipeline/sweep --no-plot
rail-recovery labels --config configs/pipeline/smoke/labels.yaml --output results/smoke-pipeline/labels
rail-recovery train --labels results/smoke-pipeline/labels/labels.csv --output results/smoke-pipeline/model --folds 2
rail-recovery fit-schedule --config configs/pipeline/smoke/schedule.yaml --output results/smoke-pipeline/schedule
rail-recovery evaluate --config configs/pipeline/smoke/evaluation.yaml --output results/smoke-pipeline/evaluation
```

`tests/experiments/test_pipeline_smoke.py` runs the same stages in a temporary folder.

# Trial run

A one-hour version of the full pipeline, to check that the controller learns before the
~11-hour run. 16 workers, one per physical core. No schedule fit (it is the slowest stage).

```bash
rail-recovery sweep --config configs/trial/sweep.yaml --output results/trial/sweep --no-plot
rail-recovery labels --config configs/trial/labels.yaml --output results/trial/labels
rail-recovery train --labels results/trial/labels/labels.csv --output results/trial/model
rail-recovery evaluate --config configs/trial/evaluation.yaml --output results/trial/evaluation
```

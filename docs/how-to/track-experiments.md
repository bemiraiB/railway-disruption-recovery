# Track experiments

Every stage logs a run to [MLflow](https://mlflow.org/) when it is installed: its settings,
headline numbers and output files. Runs go to a local `mlflow.db` file (output files to
`mlruns/`), so no server is needed.

```bash
pip install mlflow
rail-recovery sweep --config configs/sweeps/smoke.yaml --output results/smoke
mlflow ui --backend-store-uri sqlite:///mlflow.db   # then open http://127.0.0.1:5000
```

Runs are grouped by stage (`sweep`, `labels`, `train`, `evaluate`, ...). Use the MLflow table to
compare, for example, the cross-validated regret of two models, or the learned controller's gain
in two evaluations. Set `MLFLOW_TRACKING_URI` to log somewhere else, or `RAIL_RECOVERY_MLFLOW=0`
to switch logging off. Without MLflow installed, the stages run exactly as before.

"""Optional experiment tracking with MLflow.

Purpose:
    Log every pipeline run (its stage, resolved config, headline metrics
    and small output files) to MLflow, so runs can be compared side by side
    in ``mlflow ui``. Tracking is optional: without MLflow installed, or with
    ``RAIL_RECOVERY_MLFLOW=0``, nothing happens and nothing fails. Runs go to
    ``MLFLOW_TRACKING_URI`` if set, otherwise to a local ``mlflow.db`` file
    (files go to ``mlruns/``).

Inputs:
    A stage name, the config mapping, numeric metrics and the output folder.

Outputs:
    One MLflow run in experiment ``rail-recovery/<stage>``; returns its id or
    ``None`` when tracking is off.

Example:
    >>> log_run("train", {"folds": 5}, {"cv_offline_regret": 0.022}, Path("models/v1"))
"""

from __future__ import annotations

import importlib.util
import logging
import os
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)

#: Output files larger than this are not uploaded as artifacts.
MAX_ARTIFACT_BYTES = 5_000_000
#: Local store used when ``MLFLOW_TRACKING_URI`` is not set.
DEFAULT_TRACKING_URI = "sqlite:///mlflow.db"
ARTIFACT_SUFFIXES = frozenset({".json", ".md", ".png", ".csv", ".npz"})


def tracking_enabled() -> bool:
    """True when MLflow is importable and not switched off."""
    if os.environ.get("RAIL_RECOVERY_MLFLOW", "1") == "0":
        return False
    return importlib.util.find_spec("mlflow") is not None


def flatten(mapping: Mapping[str, Any], prefix: str = "") -> Iterator[tuple[str, str]]:
    """Yield ``("a.b", "value")`` pairs for a nested mapping (MLflow params are flat)."""
    for key, value in mapping.items():
        name = f"{prefix}{key}"
        if isinstance(value, Mapping):
            yield from flatten(value, f"{name}.")
        else:
            yield name, str(value)[:500]


def _artifacts(output_dir: Path) -> list[Path]:
    return sorted(
        path
        for path in output_dir.iterdir()
        if path.is_file()
        and path.suffix in ARTIFACT_SUFFIXES
        and path.stat().st_size <= MAX_ARTIFACT_BYTES
    )


def log_run(
    stage: str,
    config: Mapping[str, Any],
    metrics: Mapping[str, float],
    output_dir: Path,
    tags: Mapping[str, str] | None = None,
) -> str | None:
    """Log one finished stage to MLflow; never raises."""
    if not tracking_enabled():
        return None
    try:
        import mlflow

        if not os.environ.get("MLFLOW_TRACKING_URI"):
            mlflow.set_tracking_uri(DEFAULT_TRACKING_URI)
        mlflow.set_experiment(f"rail-recovery/{stage}")
        with mlflow.start_run(run_name=output_dir.name) as run:
            mlflow.set_tags({"stage": stage, "output_dir": str(output_dir), **(tags or {})})
            mlflow.log_params(dict(flatten(config)))
            finite = {k: float(v) for k, v in metrics.items() if v == v}  # drop NaN
            if finite:
                mlflow.log_metrics(finite)
            for path in _artifacts(output_dir):
                mlflow.log_artifact(str(path))
            return str(run.info.run_id)
    except Exception as error:  # tracking must never break an experiment
        LOGGER.warning("MLflow logging failed: %s", error)
        return None

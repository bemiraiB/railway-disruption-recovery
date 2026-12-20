"""Tests of the optional MLflow tracking.

Purpose:
    Check that parameters are flattened, that tracking can be switched off,
    and (when MLflow is installed) that a run is logged with its metrics and
    files.

Inputs:
    A temporary output folder and a temporary MLflow file store.

Outputs:
    Test pass or fail.

Example:
    pytest tests/experiments/test_tracking.py
"""

from __future__ import annotations

import json

import pytest

from rail_recovery.experiments.common.tracking import flatten, log_run, tracking_enabled


def test_flatten_nested_config():
    pairs = dict(flatten({"a": 1, "b": {"c": [1, 2], "d": {"e": "x"}}}))
    assert pairs == {"a": "1", "b.c": "[1, 2]", "b.d.e": "x"}


def test_switched_off_logs_nothing(monkeypatch, tmp_path):
    monkeypatch.setenv("RAIL_RECOVERY_MLFLOW", "0")
    assert not tracking_enabled()
    assert log_run("train", {}, {}, tmp_path) is None


def test_run_is_logged(monkeypatch, tmp_path):
    mlflow = pytest.importorskip("mlflow")
    monkeypatch.delenv("RAIL_RECOVERY_MLFLOW", raising=False)
    monkeypatch.chdir(tmp_path)  # the default store is ./mlflow.db
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    output = tmp_path / "out"
    output.mkdir()
    (output / "report.json").write_text(json.dumps({"ok": True}))
    run_id = log_run("train", {"folds": 5, "model": {"kind": "ridge"}}, {"regret": 0.02}, output)
    assert run_id is not None
    run = mlflow.get_run(run_id)
    assert run.data.params["model.kind"] == "ridge"
    assert run.data.metrics["regret"] == pytest.approx(0.02)
    assert run.data.tags["stage"] == "train"

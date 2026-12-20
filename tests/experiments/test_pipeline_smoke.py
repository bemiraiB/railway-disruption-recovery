"""End-to-end smoke test: sweep -> labels -> train -> schedule -> evaluate.

Purpose:
    Prove the whole controller pipeline runs on real Flatland scenarios and
    the C++ core, using the configs in ``configs/pipeline/smoke`` rewritten
    to a temporary folder (2 small scenarios, 0.2 s budgets).

Inputs:
    The smoke configs and the installed package.

Outputs:
    Test pass or fail (skipped without Flatland).

Example:
    pytest tests/experiments/test_pipeline_smoke.py -m sim
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import yaml

from rail_recovery.experiments.cli import main

pytestmark = pytest.mark.sim

SMOKE = Path(__file__).resolve().parents[2] / "configs" / "pipeline" / "smoke"


def _rewrite(name: str, tmp: Path, replacements: dict[str, str]) -> Path:
    data = yaml.safe_load((SMOKE / name).read_text(encoding="utf-8"))
    data["scenario_config"] = str((SMOKE / data["scenario_config"]).resolve())
    data.update({key: str(tmp / value) for key, value in replacements.items()})
    target = tmp / name
    target.write_text(yaml.safe_dump(data), encoding="utf-8")
    return target


def test_pipeline_runs_end_to_end(tmp_path):
    pytest.importorskip("flatland")
    pytest.importorskip("sklearn")
    sweep = _rewrite("sweep.yaml", tmp_path, {})
    actions = {"actions_file": "sweep/actions.json"}
    assert (
        main(["sweep", "--config", str(sweep), "--output", str(tmp_path / "sweep"), "--no-plot"])
        == 0
    )
    labels = _rewrite("labels.yaml", tmp_path, actions)
    assert main(["labels", "--config", str(labels), "--output", str(tmp_path / "labels")]) == 0
    assert (
        main(
            [
                "train",
                "--labels",
                str(tmp_path / "labels" / "labels.csv"),
                "--output",
                str(tmp_path / "model"),
                "--folds",
                "2",
            ]
        )
        == 0
    )
    schedule = _rewrite("schedule.yaml", tmp_path, actions)
    assert (
        main(["fit-schedule", "--config", str(schedule), "--output", str(tmp_path / "schedule")])
        == 0
    )
    evaluation = _rewrite(
        "evaluation.yaml",
        tmp_path,
        {
            **actions,
            "budget_table": "sweep/budget_table.json",
            "schedule": "schedule/schedule.json",
            "model_dir": "model",
        },
    )
    assert (
        main(["evaluate", "--config", str(evaluation), "--output", str(tmp_path / "evaluation")])
        == 0
    )

    results = pd.read_csv(tmp_path / "evaluation" / "results.csv")
    expected = {"best_fixed", "schedule", "bandit", "bandit_warm", "learned", "teacher"}
    assert expected <= set(results["method"])
    assert (results["final_delay"] <= results["initial_delay"]).all()
    for name in ("report.md", "summary.csv", "evaluation.png", "run_info.json"):
        assert (tmp_path / "evaluation" / name).exists()

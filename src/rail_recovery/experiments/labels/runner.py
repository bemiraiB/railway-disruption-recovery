"""Run a label-generation job set and write ``labels.csv``.

Purpose:
    Split a label run into independent jobs (one per scenario and budget),
    run them on pinned workers, and write the rows with a provenance record.
    With ``model_dir`` set it runs a DAgger round: the learned controller,
    not the teacher, decides where the walk goes.

Inputs:
    A :class:`LabelConfig` and an output directory.

Outputs:
    ``labels.csv``, a copy of ``actions.json`` and ``run_info.json`` in the
    output directory; the rows as a DataFrame.

Example:
    >>> labels = run_labels(load_label_config("configs/labels/train.yaml"), "results/labels")
    >>> labels["teacher_action"].value_counts()
"""

from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from rail_recovery.core.model.artifact import load_model
from rail_recovery.core.policies.budget_table import BudgetEntry, BudgetTable
from rail_recovery.core.policies.learned import LearnedController
from rail_recovery.experiments.common.parallel import run_jobs
from rail_recovery.experiments.common.run_info import write_run_info
from rail_recovery.experiments.common.scenarios import load_scenario, session_factory
from rail_recovery.experiments.labels.config import LabelConfig
from rail_recovery.experiments.labels.walk import walk_episode

LOGGER = logging.getLogger(__name__)


def _controller(config: LabelConfig) -> LearnedController | None:
    if config.model_dir is None:
        return None
    base = config.catalogue()["base_by_budget"]
    table = BudgetTable(tuple(BudgetEntry(float(b), a, 0.0) for b, a in base.items()))
    return LearnedController(load_model(config.model_dir), table)


def label_job(config: LabelConfig, index: int, budget: float) -> list[dict[str, Any]]:
    """Label the states of one scenario at one budget (empty if no disruption)."""
    seed, scenario = load_scenario(config.scenarios, index)
    if scenario is None or seed is None:
        return []
    rng = np.random.default_rng([seed, int(budget * 1000)])
    result = walk_episode(
        session_factory(scenario, config.solver_seed),
        config.space(),
        config.base_action(budget),
        budget_seconds=budget,
        epochs=config.epochs,
        continuation_seeds=config.continuation_seeds,
        rng=rng,
        follow_probability=config.follow_teacher_probability,
        controller=_controller(config),
        tag={"scenario_seed": seed, "budget_seconds": budget},
    )
    return result.rows


def run_labels(config: LabelConfig, output_dir: str | Path) -> pd.DataFrame:
    """Run every job, write the outputs and return the labels."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    jobs = [
        (config, index, budget)
        for index in range(config.scenarios.count)
        for budget in config.budgets_seconds
    ]

    def progress(done: int, total: int, rows: list[dict[str, Any]]) -> None:
        LOGGER.info("[%d/%d] %d states labelled", done, total, len(rows))

    rows = [
        row
        for batch in run_jobs(label_job, jobs, config.workers, progress=progress)
        for row in batch
    ]
    if not rows:
        raise RuntimeError("No states were labelled; check the scenario config")
    labels = pd.DataFrame(rows).sort_values(["scenario_seed", "budget_seconds", "epoch"])
    labels.to_csv(output / "labels.csv", index=False)
    shutil.copyfile(config.actions_file, output / "actions.json")
    write_run_info(
        output,
        config.to_dict(),
        time.perf_counter() - started,
        hashed_files={"labels.csv": output / "labels.csv"},
        stage="labels",
        metrics={
            "states": float(len(labels)),
            "teacher_differs_from_base": float(
                (labels["teacher_action"] != labels["base_action"]).mean()
            ),
        },
    )
    LOGGER.info("%d labelled states written to %s", len(labels), output)
    return labels

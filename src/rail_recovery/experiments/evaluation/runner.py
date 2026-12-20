"""Run the evaluation job set and write results, report and provenance.

Purpose:
    Expand the config into independent jobs (method x scenario x budget x
    seed, the oracle's per-action grid with one seed, and the teacher on its
    subset), run them on pinned workers in shuffled order so no method
    systematically gets a warmer machine, and write the outputs.

Inputs:
    An :class:`EvaluationConfig` and an output directory.

Outputs:
    ``results.csv``, the report files and ``run_info.json``; the results as
    a DataFrame.

Example:
    >>> results = run_evaluation(load_evaluation_config("configs/evaluation/test.yaml"), out)
"""

from __future__ import annotations

import logging
import random
import time
from pathlib import Path
from typing import Any

import pandas as pd

from rail_recovery.experiments.common.parallel import run_jobs
from rail_recovery.experiments.common.run_info import write_run_info
from rail_recovery.experiments.evaluation.config import EvaluationConfig
from rail_recovery.experiments.evaluation.methods import FIXED_PREFIX, action_space, evaluation_job
from rail_recovery.experiments.evaluation.report import (
    LONG_BUDGET_SECONDS,
    REFERENCE,
    write_report,
)
from rail_recovery.experiments.evaluation.stats import (
    per_scenario,
    pooled_gain,
    relative_gains,
    with_oracle,
)

LOGGER = logging.getLogger(__name__)


def build_jobs(config: EvaluationConfig) -> list[tuple[Any, ...]]:
    """Every job of the evaluation, in a reproducibly shuffled order."""
    slots = range(config.scenarios.count)
    jobs = [
        (config, method, index, budget, seed)
        for method in config.methods
        for index in slots
        for budget in config.budgets_seconds
        for seed in config.solver_seeds
    ]
    if config.oracle:
        jobs += [
            (config, FIXED_PREFIX + action.name, index, budget, config.solver_seeds[0])
            for action in action_space(config)
            for index in slots
            for budget in config.budgets_seconds
        ]
    teacher = config.teacher
    jobs += [
        (config, "teacher", index, budget, config.solver_seeds[0])
        for index in range(min(teacher.scenarios, config.scenarios.count))
        for budget in teacher.budgets_seconds
    ]
    random.Random(0).shuffle(jobs)
    return jobs


def headline_metrics(results: pd.DataFrame) -> dict[str, float]:
    """Pooled short-budget gain and its lower bound per method, for tracking."""
    scenarios = with_oracle(per_scenario(results))
    budgets = [b for b in scenarios["time_budget_seconds"].unique() if b < LONG_BUDGET_SECONDS]
    metrics: dict[str, float] = {}
    for method in sorted(set(scenarios["method"]) - {REFERENCE}):
        if method.startswith("fixed:"):
            continue
        mean, lower, _ = pooled_gain(relative_gains(scenarios, method, REFERENCE), budgets)
        metrics[f"gain_short.{method}"] = mean
        metrics[f"gain_short_lower.{method}"] = lower
    return metrics


def run_evaluation(config: EvaluationConfig, output_dir: str | Path) -> pd.DataFrame:
    """Run every job, write the outputs and return the raw results."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    jobs = build_jobs(config)
    LOGGER.info("Evaluation: %d jobs on %d worker(s)", len(jobs), config.workers)

    def progress(done: int, total: int, row: dict[str, Any] | None) -> None:
        if row and (done % 25 == 0 or done == total):
            LOGGER.info("[%d/%d] %s", done, total, row["method"])

    rows = [r for r in run_jobs(evaluation_job, jobs, config.workers, progress=progress) if r]
    if not rows:
        raise RuntimeError("No evaluation job produced a result")
    results = pd.DataFrame(rows).sort_values(
        ["method", "scenario_seed", "time_budget_seconds", "solver_seed"]
    )
    results.to_csv(output / "results.csv", index=False)
    write_report(results, output)
    hashed = {"results.csv": output / "results.csv"}
    if config.model_dir is not None:
        hashed["model.npz"] = config.model_dir / "model.npz"
    write_run_info(
        output,
        config.to_dict(),
        time.perf_counter() - started,
        hashed_files=hashed,
        stage="evaluate",
        metrics=headline_metrics(results),
    )
    return results

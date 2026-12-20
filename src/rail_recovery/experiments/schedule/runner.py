"""Fit the best open-loop schedule per budget on training scenarios.

Purpose:
    Produce ``schedule.json`` for the schedule baseline. For each budget,
    coordinate descent (``fit_schedule``) starts from the base action in
    every epoch and scores each candidate sequence by its mean final delay
    over the training scenarios, run in parallel on pinned workers.

Inputs:
    A YAML config: ``scenario_config``, ``scenarios``, ``budgets_seconds``,
    ``actions_file``, ``epochs``, ``sweeps``, ``solver_seed``, ``workers``.

Outputs:
    ``schedule.json``, ``schedule_fit.csv`` (every scored sequence) and
    ``run_info.json``.

Example:
    rail-recovery fit-schedule --config configs/schedule/train.yaml --output results/schedule
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.episode import EpisodeConfig, run_episode
from rail_recovery.core.policies.schedule import ScheduleController, fit_schedule
from rail_recovery.experiments.common.parallel import run_jobs
from rail_recovery.experiments.common.run_info import write_run_info
from rail_recovery.experiments.common.scenarios import ScenarioSet, load_scenario, session_factory

LOGGER = logging.getLogger(__name__)


def schedule_job(
    scenarios: ScenarioSet, index: int, budget: float, names: tuple[str, ...], seed: int
) -> float:
    """Final delay of one schedule on one scenario (``nan`` without a disruption)."""
    _, scenario = load_scenario(scenarios, index)
    if scenario is None:
        return float("nan")
    controller = ScheduleController({budget: tuple(Action.parse(n) for n in names)})
    result = run_episode(
        session_factory(scenario, seed), controller, EpisodeConfig(budget, len(names), seed)
    )
    return result.final_delay


def fit_all(data: dict[str, Any], base_dir: Path, output: Path) -> ScheduleController:
    """Fit one schedule per budget and write the outputs."""
    scenarios = ScenarioSet.from_mapping(data["scenario_config"], data["scenarios"], base_dir)
    catalogue = json.loads((base_dir / data["actions_file"]).read_text(encoding="utf-8"))
    space = ActionSpace.from_names(catalogue["actions"])
    epochs, workers = int(data.get("epochs", 8)), int(data.get("workers", 1))
    seed = int(data.get("solver_seed", 0))
    log: list[dict[str, Any]] = []
    schedules = {}
    for budget in (float(b) for b in data["budgets_seconds"]):
        base_key = min(catalogue["base_by_budget"], key=lambda b: abs(float(b) - budget))
        base = Action.parse(catalogue["base_by_budget"][base_key])

        def evaluate(schedule: tuple[Action, ...], budget: float = budget) -> float:
            names = tuple(a.name for a in schedule)
            jobs = [(scenarios, i, budget, names, seed) for i in range(scenarios.count)]
            score = float(np.nanmean(list(run_jobs(schedule_job, jobs, workers))))
            log.append({"time_budget_seconds": budget, "schedule": " ".join(names), "mean": score})
            LOGGER.info("%g s: %s -> %.1f", budget, " ".join(names), score)
            return score

        best, _ = fit_schedule(evaluate, space, base, epochs, int(data.get("sweeps", 2)))
        schedules[budget] = best
    controller = ScheduleController(schedules)
    output.mkdir(parents=True, exist_ok=True)
    controller.save(output / "schedule.json")
    pd.DataFrame(log).to_csv(output / "schedule_fit.csv", index=False)
    return controller


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Options of the fit-schedule command."""
    parser.add_argument("--config", type=Path, required=True, help="schedule config YAML")
    parser.add_argument("--output", type=Path, required=True, help="output directory")
    parser.add_argument("--workers", type=int, help="parallel worker processes")
    parser.add_argument("--num-scenarios", type=int, help="override the number of scenarios")
    parser.add_argument("--sweeps", type=int, help="override the coordinate-descent sweeps")


def run(args: argparse.Namespace) -> int:
    """Fit schedules from parsed arguments."""
    started = time.perf_counter()
    data = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    if args.workers:
        data["workers"] = args.workers
    if args.num_scenarios:
        data["scenarios"] = {**data["scenarios"], "count": args.num_scenarios}
    if args.sweeps:
        data["sweeps"] = args.sweeps
    fit_all(data, args.config.parent, args.output)
    fit_log = pd.read_csv(args.output / "schedule_fit.csv")
    best = fit_log.groupby("time_budget_seconds")["mean"].min()
    metrics = {f"best_mean_delay.{b:g}s": float(v) for b, v in best.items()}
    write_run_info(
        args.output, data, time.perf_counter() - started, stage="fit-schedule", metrics=metrics
    )
    return 0

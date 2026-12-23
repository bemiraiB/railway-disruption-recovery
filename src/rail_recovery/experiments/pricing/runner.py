"""Prepare disruption problems and run every method on them.

Purpose:
    Load the method list, generate and save the repair problems, and run each
    (problem, method, solver seed) once, one run per pinned core and in a
    shuffled order. Every plan is checked with code the planner does not
    share. Finished runs are appended at once and skipped after a restart.

Inputs:
    A YAML file with ``solver_seeds``, ``checkpoints`` and ``methods``
    (``configs/pricing/check.yaml``), scenario configs and an output folder.

Outputs:
    ``problems/<trains>_<seed>.pkl`` and ``runs.csv`` in the output folder.

Example:
    >>> config = load_check_config("configs/pricing/check.yaml")
    >>> run_all(config, Path("results/pricing"), cpus=[0, 1, 2, 3])
"""

from __future__ import annotations

import csv
import logging
import pickle
import random
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import yaml

from rail_recovery.adapters.lns import solve, solve_priced
from rail_recovery.core.domain import RepairProblem
from rail_recovery.core.metrics import delay_at_budget
from rail_recovery.core.plan_check import find_plan_error
from rail_recovery.core.ordering import OrderingSettings
from rail_recovery.core.pricing import (
    PricedRepairSettings,
    PricedSearch,
    PricingRun,
    PricingSettings,
    PricingStart,
)
from rail_recovery.core.settings import SearchSettings
from rail_recovery.experiments.common.parallel import run_jobs

LOGGER = logging.getLogger(__name__)
PRESETS = {"paper": PricingSettings.paper, "trains": PricingSettings.trains}


@dataclass(frozen=True)
class Method:
    """One planner setting; ``pricing`` is ``None`` for plain MAPF-LNS."""

    name: str
    budget_seconds: float
    group_size: int = 8
    pricing: PricingSettings | None = None
    ordering: OrderingSettings | None = None


@dataclass(frozen=True)
class CheckConfig:
    """What to run on every problem."""

    methods: tuple[Method, ...]
    solver_seeds: tuple[int, ...]
    checkpoints: tuple[float, ...]


def _method(name: str, raw: dict[str, Any]) -> Method:
    options = dict(raw)
    engine = options.pop("engine")
    budget = float(options.pop("budget"))
    group_size = int(options.pop("group_size", 8))
    if engine == "lns":
        if options:
            raise ValueError(f"{name}: unknown options {sorted(options)}")
        return Method(name, budget, group_size)
    if engine != "arp":
        raise ValueError(f"{name}: engine must be lns or arp, not {engine!r}")
    settings = PRESETS[options.pop("preset")]()
    if "search" in options:
        options["search"] = PricedSearch(options["search"])
    if "starts" in options:
        options["starts"] = tuple(PricingStart(value) for value in options["starts"])
    ordering = options.pop("ordering", None)
    return Method(
        name,
        budget,
        group_size,
        replace(settings, **options),
        None if ordering is None else OrderingSettings(**ordering),
    )


def load_check_config(path: str | Path) -> CheckConfig:
    """Read the method list, solver seeds and checkpoints."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return CheckConfig(
        methods=tuple(_method(name, options) for name, options in raw["methods"].items()),
        solver_seeds=tuple(int(seed) for seed in raw["solver_seeds"]),
        checkpoints=tuple(float(value) for value in raw["checkpoints"]),
    )


def prepare_problem(scenario_config: str, seed: int, folder: str) -> str:
    """Generate one scenario and save its repair problem; returns a status line."""
    from rail_recovery.adapters.flatland.scenarios import (
        NoDisruptionError,
        ScenarioGenerationError,
        generate_disruption_scenario,
        load_scenario_config,
    )

    config = load_scenario_config(scenario_config)
    name = f"{config.environment.number_of_agents}_{seed}"
    path = Path(folder) / "problems" / f"{name}.pkl"
    if path.exists():
        return f"{name}: already there"
    try:
        scenario = generate_disruption_scenario(config, seed)
    except (NoDisruptionError, ScenarioGenerationError) as error:
        return f"{name}: dropped ({error})"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(scenario.problem))
    return f"{name}: ready"


def run_method(
    problem_path: str, method: Method, seed: int, checkpoints: Sequence[float]
) -> dict[str, Any]:
    """Run one method once and return its row of ``runs.csv``."""
    problem: RepairProblem = pickle.loads(Path(problem_path).read_bytes())
    trains, scenario_seed = Path(problem_path).stem.split("_")
    runs: tuple[PricingRun, ...] = ()
    if method.pricing is None:
        lns = SearchSettings(method.group_size, method.budget_seconds, seed=seed)
        result = solve(problem, lns)
    else:
        result, runs = solve_priced(
            problem,
            PricedRepairSettings(
                method.budget_seconds,
                method.pricing,
                method.group_size,
                seed=seed,
                ordering=method.ordering,
            ),
        )
    row: dict[str, Any] = {
        "trains": int(trains),
        "scenario_seed": int(scenario_seed),
        "method": method.name,
        "solver_seed": seed,
        "budget": method.budget_seconds,
        "initial_delay": result.initial_delay,
        "final_delay": result.final_delay,
        "seconds": round(result.runtime_seconds, 3),
        "iterations": result.iterations,
        "plan_error": find_plan_error(problem, result.paths) or "",
        "pricing_feasible": "/".join(str(int(run.feasible)) for run in runs),
        "pricing_repaired": "/".join(str(int(run.repaired)) for run in runs),
        "pricing_rounds": "/".join(str(run.rounds) for run in runs),
        "pricing_delay": "/".join(str(run.delay_after) for run in runs),
        "pricing_seconds": "/".join(f"{run.seconds:.2f}" for run in runs),
    }
    for checkpoint in checkpoints:
        reached = checkpoint <= method.budget_seconds
        row[f"delay_{checkpoint:g}s"] = delay_at_budget(result.curve, checkpoint) if reached else ""
    return row


def _finished(path: Path) -> set[tuple[str, str, str, str]]:
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as handle:
        return {
            (row["trains"], row["scenario_seed"], row["method"], row["solver_seed"])
            for row in csv.DictReader(handle)
        }


def run_all(config: CheckConfig, output: Path, cpus: Sequence[int]) -> Path:
    """Run what is still missing from ``runs.csv``, one run per CPU in ``cpus``."""
    path = output / "runs.csv"
    finished = _finished(path)
    jobs = [
        (str(problem), method, seed, config.checkpoints)
        for problem in sorted((output / "problems").glob("*.pkl"))
        for method in config.methods
        for seed in config.solver_seeds
        if (*problem.stem.split("_"), method.name, str(seed)) not in finished
    ]
    random.Random(0).shuffle(jobs)

    def progress(done: int, total: int, row: dict[str, Any]) -> None:
        LOGGER.info("%d/%d %s_%s %s", done, total, row["trains"], row["scenario_seed"],
                    row["method"])  # fmt: skip

    for row in run_jobs(run_method, jobs, workers=len(cpus), cpus=cpus, progress=progress):
        new = not path.exists()
        with path.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(row))
            if new:
                writer.writeheader()
            writer.writerow(row)
    return path

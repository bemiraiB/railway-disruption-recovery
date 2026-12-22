"""Run our engine and the reference MAPF-LNS program on the same MovingAI instances.

Purpose:
    For every (map, scenario, seed) of a parity config, run our C++ engine in
    MAPF-LNS mode and the authors' reference program (a local build, never
    part of this repository) with the same settings, and record the first and
    final sum of costs and the improvement curve of each run.

Inputs:
    A :class:`ParityConfig` (loaded from ``configs/parity/*.yaml``) and an
    output folder.

Outputs:
    ``runs.csv`` (one row per run) and ``curves.csv`` (one row per
    improvement: time, iteration, cost) in the output folder, appended after
    every run so an interrupted check can resume.

Example:
    >>> config = load_parity_config("configs/parity/paper_maps.yaml")
    >>> run_parity(config, Path("results/parity/paper_maps"))
"""

from __future__ import annotations

import csv
import os
import random
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

from rail_recovery.adapters.movingai import solve_movingai
from rail_recovery.core.domain import InitialSolution
from rail_recovery.experiments.parity import reference

#: One improvement: (seconds, iteration, cost).
CurvePoint = tuple[float, int, int]

#: First plan of our engine for each ``ours_init`` value: our own PP or PPS, or the
#: original MAPF-LNS code's solver ("orig-..."), whose plan our engine then repairs.
OURS_INIT = {
    "PP": InitialSolution.PRIORITIZED_PLANNING,
    "PPS": InitialSolution.PUSH_AND_SWAP,
    "orig-PP": InitialSolution.PRIORITIZED_PLANNING,
    "orig-PPS": InitialSolution.PRIORITIZED_PLANNING,
    "orig-EECBS": InitialSolution.PRIORITIZED_PLANNING,
}


@dataclass(frozen=True)
class MapSpec:
    """One benchmark row: a map, its number of agents and the settings for that row."""

    name: str
    agents: int
    group_size: int  # neighbourhood size N
    reference_init: str = "PP"  # first-plan solver of the reference program (PP, PPS, EECBS)
    ours_init: str = "PP"  # first plan for our engine: PP, PPS, or orig-PP/PPS/EECBS


@dataclass(frozen=True)
class ParityConfig:
    """Instances and shared settings of a parity check."""

    data_dir: Path  # holds maps/<name>.map and scen/scen-random/<name>-random-<i>.scen
    reference_binary: Path  # the reference MAPF-LNS executable (built locally)
    maps: tuple[MapSpec, ...]
    scenarios: tuple[int, ...]
    seeds: tuple[int, ...]
    time_budget_seconds: float = 60.0
    workers: int = 1


@dataclass(frozen=True)
class ParityTask:
    """One run: an engine on one instance with one seed."""

    engine: str  # "ours" or "reference"
    map_name: str
    num_agents: int
    scenario: int
    seed: int


def _ours_init(row: dict[str, Any], data: dict[str, Any]) -> str:
    """The row's first plan for our engine.

    "same" means the reference program's solver run by the original code ("orig-...").
    """
    value = str(row.get("ours_init", data.get("ours_init", "PP")))
    if value == "same":
        value = "orig-" + str(row.get("reference_init", data.get("reference_init", "PP")))
    if value not in OURS_INIT:
        raise ValueError(f"ours_init must be one of {sorted(OURS_INIT)} or same, not {value}")
    return value


def load_parity_config(path: str | Path) -> ParityConfig:
    """Load a parity config; relative paths are resolved against the file's folder."""
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))

    def resolve(value: str) -> Path:
        expanded = Path(os.path.expandvars(value))
        return expanded if expanded.is_absolute() else (path.parent / expanded).resolve()

    return ParityConfig(
        data_dir=resolve(data["data_dir"]),
        reference_binary=resolve(data["reference_binary"]),
        maps=tuple(
            MapSpec(
                str(m["map"]),
                int(m["agents"]),
                int(m.get("group_size", data.get("group_size", 8))),
                str(m.get("reference_init", data.get("reference_init", "PP"))),
                _ours_init(m, data),
            )
            for m in data["maps"]
        ),
        scenarios=tuple(int(s) for s in data["scenarios"]),
        seeds=tuple(int(s) for s in data["seeds"]),
        time_budget_seconds=float(data.get("time_budget_seconds", 60.0)),
        workers=int(data.get("workers", 1)),
    )


def _spec(config: ParityConfig, task: ParityTask) -> MapSpec:
    return next(m for m in config.maps if (m.name, m.agents) == (task.map_name, task.num_agents))


def _paths(config: ParityConfig, task: ParityTask) -> tuple[Path, Path]:
    map_path = config.data_dir / "maps" / f"{task.map_name}.map"
    scen = config.data_dir / "scen" / "scen-random" / f"{task.map_name}-random-{task.scenario}.scen"
    return map_path, scen


def run_ours(config: ParityConfig, task: ParityTask) -> tuple[dict[str, Any], list[CurvePoint]]:
    """Run our engine (MAPF-LNS mode, adaptive neighbourhoods) on one instance.

    The first plan comes from the row's ``ours_init``: our PP or PPS, or the original
    code's solver (its time counts against the budget).
    """
    map_path, scen = _paths(config, task)
    spec = _spec(config, task)
    plan, plan_seconds = None, 0.0
    if spec.ours_init.startswith("orig-"):  # the original code's first plan, then our LNS
        plan, plan_seconds = reference.first_plan(map_path, scen, task.num_agents,
                                                  config.time_budget_seconds,
                                                  spec.ours_init[5:], task.seed)  # fmt: skip
    initial = OURS_INIT[spec.ours_init]
    run = solve_movingai(map_path, scen, task.num_agents, spec.group_size,
                         config.time_budget_seconds, task.seed, initial=initial,
                         first_plan=plan, first_plan_seconds=plan_seconds)  # fmt: skip
    row = {
        "initial_cost": run.initial_cost,
        "final_cost": run.final_cost,
        "sum_of_distances": run.sum_of_distances,
        "iterations": run.iterations,
        "initial_seconds": run.initial_seconds,
    }
    return row, list(run.curve)


def run_reference(
    config: ParityConfig, task: ParityTask
) -> tuple[dict[str, Any], list[CurvePoint]]:
    """Run the reference program: the row's first-plan solver, then PP repairs."""
    map_path, scen = _paths(config, task)
    spec = _spec(config, task)
    rows = reference.anytime_run(config.reference_binary, map_path, scen, task.num_agents,
                                 config.time_budget_seconds, spec.group_size,
                                 spec.reference_init, task.seed)  # fmt: skip
    costs = [int(r["sum of costs"]) for r in rows]
    times = [float(r["runtime"]) for r in rows]
    curve: list[CurvePoint] = [(times[0], 0, costs[0])]
    for iteration in range(1, len(rows)):
        if costs[iteration] < curve[-1][2]:
            curve.append((times[iteration], iteration, costs[iteration]))
    row = {
        "initial_cost": costs[0],
        "final_cost": costs[-1],
        "sum_of_distances": int(rows[0]["sum of distances"]),
        "iterations": len(rows) - 1,
        "initial_seconds": times[0],
    }
    return row, curve


def _run_task(
    config: ParityConfig, task: ParityTask
) -> tuple[ParityTask, dict[str, Any], list[CurvePoint]]:
    runner = run_ours if task.engine == "ours" else run_reference
    try:
        row, curve = runner(config, task)
    except Exception as error:  # a run that finds no plan is a result, not a crash
        failed = {"initial_cost": -1, "final_cost": -1, "sum_of_distances": -1, "iterations": 0}
        message = reference.short_error(error)
        return task, {**failed, "initial_seconds": "", "success": 0, "error": message}, []
    return task, {**row, "success": 1, "error": ""}, curve


def parity_tasks(config: ParityConfig) -> list[ParityTask]:
    """Every run of the config, shuffled so both engines share the machine's load evenly."""
    tasks = [
        ParityTask(engine, spec.name, spec.agents, scenario, seed)
        for spec in config.maps
        for scenario in config.scenarios
        for seed in config.seeds
        for engine in ("ours", "reference")
    ]
    random.Random(0).shuffle(tasks)
    return tasks


RUN_FIELDS = [
    "engine",
    "map_name",
    "num_agents",
    "scenario",
    "seed",
    "initial_cost",
    "final_cost",
    "sum_of_distances",
    "iterations",
    "initial_seconds",
    "success",
    "error",
]
CURVE_FIELDS = [
    "engine",
    "map_name",
    "num_agents",
    "scenario",
    "seed",
    "seconds",
    "iteration",
    "cost",
]


def _done_tasks(runs_path: Path) -> set[ParityTask]:
    if not runs_path.exists():
        return set()
    with runs_path.open(encoding="utf-8") as handle:
        return {
            ParityTask(
                r["engine"], r["map_name"], int(r["num_agents"]), int(r["scenario"]), int(r["seed"])
            )
            for r in csv.DictReader(handle)
        }


def _append(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)


def run_parity(config: ParityConfig, out_dir: Path) -> Path:
    """Run every task with ``config.workers`` processes, saving after each run.

    Runs already in ``runs.csv`` are skipped, so an interrupted check resumes where it
    stopped.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    runs_path, curves_path = out_dir / "runs.csv", out_dir / "curves.csv"
    done = _done_tasks(runs_path)
    tasks = [task for task in parity_tasks(config) if task not in done]
    with ProcessPoolExecutor(max_workers=config.workers) as pool:
        futures = [pool.submit(_run_task, config, task) for task in tasks]
        for count, future in enumerate(as_completed(futures), start=1):
            task, row, curve = future.result()
            # Curves first: a run counts as done only once its row is in runs.csv.
            _append(
                curves_path,
                CURVE_FIELDS,
                [{**asdict(task), "seconds": t, "iteration": i, "cost": c} for t, i, c in curve],
            )
            _append(runs_path, RUN_FIELDS, [{**asdict(task), **row}])
            print(
                f"[{count}/{len(tasks)}] {task.engine} {task.map_name} scen{task.scenario} "
                f"seed{task.seed}: {row['initial_cost']} -> {row['final_cost']}",
                flush=True,
            )
    return out_dir

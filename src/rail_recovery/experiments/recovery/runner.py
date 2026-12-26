"""Run every method on every breakdown, one run per pinned core.

Purpose:
    Load the timetables, start each breakdown and run each (timetable,
    breakdown, method, solver seed) once, in a shuffled order. Every plan is
    checked with code the planner does not share. Finished runs are appended at
    once and skipped after a restart.

Inputs:
    A :class:`RecoveryCheck` and an output folder with ``timetables/*.pkl``.

Outputs:
    ``runs.csv`` in the output folder.

Example:
    >>> run_all(load_recovery_check("configs/recovery/check.yaml"), Path("results/r"), cpus=[0])
"""

from __future__ import annotations

import csv
import logging
import pickle
import random
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from rail_recovery.adapters.lns import solve_priced, solve_recovery
from rail_recovery.core.domain import RepairProblem
from rail_recovery.core.lateness import added_lateness
from rail_recovery.core.plan_check import find_plan_error
from rail_recovery.core.recovery import RecoveryMethod, RecoveryReport, RecoverySettings
from rail_recovery.experiments.common.parallel import run_jobs
from rail_recovery.experiments.recovery.breakdowns import Breakdown, start_breakdown
from rail_recovery.experiments.recovery.config import Method, RecoveryCheck

LOGGER = logging.getLogger(__name__)
KEY = ("trains", "map_seed", "breakdown", "method", "solver_seed")


def run_method(
    timetable_path: str, breakdown: Breakdown, method: Method, seed: int
) -> dict[str, Any]:
    """Run one method once and return its row of ``runs.csv``."""
    timetable: RepairProblem = pickle.loads(Path(timetable_path).read_bytes())
    trains, map_seed = Path(timetable_path).stem.split("_")
    problem, hit = start_breakdown(timetable, int(map_seed), breakdown)
    start = time.perf_counter()
    report = RecoveryReport(RecoveryMethod.SAFE_PLAN)
    if isinstance(method.settings, RecoverySettings):
        result, report = solve_recovery(problem, replace(method.settings, seed=seed))
    else:
        result, _ = solve_priced(problem, replace(method.settings, seed=seed))
    wall_seconds = time.perf_counter() - start
    late = added_lateness(problem, result.paths, hit)
    first = report.first_plan_seconds
    return {
        "trains": int(trains),
        "map_seed": int(map_seed),
        "breakdown": breakdown.name,
        "method": method.name,
        "solver_seed": seed,
        "budget": method.settings.time_budget_seconds,
        "running": late.running,
        "late": late.late,
        "net": late.net,
        "broken_late": late.broken,
        "knock_on": late.knock_on,
        "late_trains": late.late_trains,
        "seconds": round(result.runtime_seconds, 3),
        "wall_seconds": round(wall_seconds, 3),
        "plan_error": find_plan_error(problem, result.paths) or "",
        "safe_plan_delay": result.initial_delay,
        "method_delay": report.delay_after,
        "final_delay": result.final_delay,
        "complete": int(report.complete),
        "adopted": int(report.adopted),
        "first_plan_seconds": "" if first is None else round(first, 3),
        "method_seconds": round(report.seconds, 3),
        "mixes": report.mixes,
        "safe_paths": report.safe_paths,
        "pushes": report.pushes,
        "clashes_at_start": report.clashes_at_start,
        "clashes_at_end": report.clashes_at_end,
        "iterations": result.iterations,
        "handed_over_at": "" if report.handed_over_at is None else round(report.handed_over_at, 3),
    }


def _finished(path: Path) -> set[tuple[str, ...]]:
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as handle:
        return {tuple(row[column] for column in KEY) for row in csv.DictReader(handle)}


def run_all(check: RecoveryCheck, output: Path, cpus: Sequence[int]) -> Path:
    """Run what is still missing from ``runs.csv``, one run at a time per CPU in ``cpus``."""
    path = output / "runs.csv"
    finished = _finished(path)
    jobs = [
        (str(timetable), breakdown, method, seed)
        for timetable in sorted((output / "timetables").glob("*.pkl"))
        for breakdown in check.breakdowns
        for method in check.methods
        for seed in check.solver_seeds
        if (*timetable.stem.split("_"), breakdown.name, method.name, str(seed)) not in finished
    ]
    random.Random(0).shuffle(jobs)

    def progress(done: int, total: int, row: dict[str, Any]) -> None:
        LOGGER.info("%d/%d %s", done, total, " ".join(str(row[column]) for column in KEY))

    with path.open("a", encoding="utf-8", newline="") as handle:
        writer: csv.DictWriter[str] | None = None
        for row in run_jobs(run_method, jobs, workers=len(cpus), cpus=cpus, progress=progress):
            if writer is None:
                writer = csv.DictWriter(handle, fieldnames=list(row))
                if handle.tell() == 0:
                    writer.writeheader()
            writer.writerow(row)
            handle.flush()
    return path

"""Scenario check and timing pilot for large disruption scenarios (200-400 trains).

Purpose:
    ``check``: generate scenarios for each large scenario config and record the
    generation time, the first repair plan (delay propagation, as in the sweeps,
    and randomised prioritised planning from scratch), its time, the initial
    total delay and the peak memory of the process. Each generated problem is
    saved so the pilot does not have to generate it again.
    ``pilot``: run the MAPF-LNS engine (original rules, adaptive neighbourhoods)
    on the saved problems for each group size, one seed, and record the delay at
    the checkpoints and the repair iterations per second.
    Every job runs in its own process, pinned to one performance core when
    ``--cores`` is given, with at most one job per listed core at a time.

Inputs:
    ``--configs`` (scenario YAML files), ``--seeds``, ``--sizes``, ``--budget``,
    ``--checkpoints``, ``--cores`` (logical CPU ids) and ``--output``.

Outputs:
    ``check.csv`` and ``problems/<trains>_<seed>.pkl``, or ``pilot.csv`` and
    ``pilot_curves.csv``, in ``--output``.

Example:
    python scripts/large_pilot.py check --configs configs/scenarios/large_200.yaml \
        --seeds 5000 5001 5002 --cores 10 12 14 --output results/headroom_large
"""

from __future__ import annotations

import argparse
import multiprocessing as mp
import pickle
import time
from pathlib import Path
from typing import Any

import pandas as pd
import psutil

from rail_recovery.adapters.flatland.scenarios import (
    generate_disruption_scenario,
    load_scenario_config,
)
from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import InitialSolution, Neighbourhood, SearchMode
from rail_recovery.core.metrics import delay_at_budget
from rail_recovery.core.settings import SearchSettings


def _peak_mb() -> float:
    return psutil.Process().memory_info().peak_wset / 2**20


def check_job(config_path: str, seed: int, output: str) -> dict[str, Any]:
    config = load_scenario_config(config_path)
    trains = config.environment.number_of_agents
    row: dict[str, Any] = {"trains": trains, "seed": seed, "width": config.environment.width}
    start = time.perf_counter()
    try:
        scenario = generate_disruption_scenario(config, seed)
    except Exception as error:  # reported, not raised: a failure is a result here
        row.update(
            generated=False,
            error=repr(error)[:200],
            generation_s=time.perf_counter() - start,
            peak_mb=_peak_mb(),
        )
        return row
    row.update(
        generated=True,
        generation_s=time.perf_counter() - start,
        disruption_step=scenario.time_step,
        active_trains=scenario.num_active_trains,
        broken_trains=len(scenario.broken_trains),
    )
    problem = scenario.problem
    path = Path(output) / "problems" / f"{trains}_{seed}.pkl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(problem))
    for label, initial in (
        ("dp", InitialSolution.DELAY_PROPAGATION),
        ("pp", InitialSolution.PRIORITIZED_PLANNING),
    ):
        settings = SearchSettings(
            group_size=1,
            max_iterations=0,
            seed=seed,
            mode=SearchMode.ORIGINAL,
            time_budget_seconds=600.0,
        )
        start = time.perf_counter()
        result = solve(problem, settings, initial)
        planned = sum(p is not None for p in result.paths)
        row.update(
            {
                f"{label}_ok": result.success,
                f"{label}_s": time.perf_counter() - start,
                f"{label}_planned": planned,
                f"{label}_initial_delay": result.initial_delay,
                f"{label}_message": result.message[:120],
            }
        )
    row["peak_mb"] = _peak_mb()
    return row


def pilot_job(
    problem_path: str, size: int, budget: float, checkpoints: list[float]
) -> dict[str, Any]:
    start = time.perf_counter()
    problem = pickle.loads(Path(problem_path).read_bytes())
    trains, seed = (int(x) for x in Path(problem_path).stem.split("_"))
    settings = SearchSettings(
        group_size=size,
        time_budget_seconds=budget,
        seed=0,
        neighbourhood=Neighbourhood.ADAPTIVE,
        mode=SearchMode.ORIGINAL,
    )
    solved = time.perf_counter()
    result = solve(problem, settings, InitialSolution.DELAY_PROPAGATION)
    done = time.perf_counter()
    row: dict[str, Any] = {
        "trains": trains,
        "seed": seed,
        "group_size": size,
        "success": result.success,
        "initial_delay": result.initial_delay,
        "final_delay": result.final_delay,
        "iterations": result.iterations,
        "accepted": result.accepted_iterations,
        "first_plan_s": result.initial_solution_seconds,
        "search_s": result.runtime_seconds,
        "wall_s_incl_setup": done - start,
        "load_s": solved - start,
        "peak_mb": _peak_mb(),
    }
    search = max(result.runtime_seconds - result.initial_solution_seconds, 1e-9)
    row["iters_per_s"] = result.iterations / search
    for t in checkpoints:
        row[f"delay_{t:g}s"] = delay_at_budget(result.curve, t)
    row["curve"] = [(p.elapsed_seconds, p.iteration, p.total_delay) for p in result.curve]
    return row


def _worker(func: Any, args: tuple[Any, ...], core: int | None, queue: Any) -> None:
    if core is not None:
        psutil.Process().cpu_affinity([core])
    try:
        row = func(*args)
    except Exception as error:
        row = {"args": repr(args), "crash": repr(error)[:300]}
    row["core"] = core
    queue.put(row)


def run_jobs(jobs: list[tuple[Any, tuple[Any, ...]]], cores: list[int | None]) -> list[dict]:
    ctx = mp.get_context("spawn")
    queue = ctx.Queue()
    free, running, rows = list(cores), {}, []
    pending = list(jobs)
    while pending or running:
        while pending and free:
            core = free.pop(0)
            func, args = pending.pop(0)
            proc = ctx.Process(target=_worker, args=(func, args, core, queue))
            proc.start()
            running[proc.pid] = (proc, core)
        row = queue.get()
        rows.append(row)
        print({k: v for k, v in row.items() if k != "curve"}, flush=True)
        for pid, (proc, core) in list(running.items()):
            proc.join(timeout=0.5)
            if not proc.is_alive():
                running.pop(pid)
                free.append(core)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["check", "pilot"])
    parser.add_argument("--configs", nargs="+", default=[])
    parser.add_argument("--seeds", type=int, nargs="+", default=[5000, 5001, 5002])
    parser.add_argument("--sizes", type=int, nargs="+", default=[8, 16, 32, 64])
    parser.add_argument("--budget", type=float, default=60.0)
    parser.add_argument("--checkpoints", type=float, nargs="+", default=[5, 15, 30, 60])
    parser.add_argument("--cores", type=int, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cores: list[int | None] = list(args.cores) if args.cores else [None] * 3
    started = time.perf_counter()
    if args.command == "check":
        jobs = [(check_job, (c, s, str(args.output))) for c in args.configs for s in args.seeds]
        pd.DataFrame(run_jobs(jobs, cores)).to_csv(args.output / "check.csv", index=False)
    else:
        problems = sorted(
            (args.output / "problems").glob("*.pkl"),
            key=lambda p: [int(x) for x in p.stem.split("_")],
        )
        # largest scenarios first, so the slowest jobs do not finish last
        jobs = [
            (pilot_job, (str(p), g, args.budget, args.checkpoints))
            for p in reversed(problems)
            for g in args.sizes
        ]
        rows = run_jobs(jobs, cores)
        curves = [
            {
                "trains": r["trains"],
                "seed": r["seed"],
                "group_size": r["group_size"],
                "elapsed_s": e,
                "iteration": i,
                "total_delay": d,
            }
            for r in rows
            if "curve" in r
            for e, i, d in r.pop("curve")
        ]
        pd.DataFrame(rows).to_csv(args.output / "pilot.csv", index=False)
        pd.DataFrame(curves).to_csv(args.output / "pilot_curves.csv", index=False)
    print(f"total wall time {time.perf_counter() - started:.0f} s")


if __name__ == "__main__":
    main()

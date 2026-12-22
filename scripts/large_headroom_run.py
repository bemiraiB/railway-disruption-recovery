"""Full large-scale headroom run: prepare scenarios, then run every (size, seed) pair.

Purpose:
    ``prepare``: generate each scenario (with the polished-timetable configs) and
    save the repair problem, so every run starts from the same input.
    ``run``: run the MAPF-LNS engine (original rules, adaptive neighbourhoods,
    strict acceptance) on every saved problem for each group size and solver seed,
    in a shuffled order fixed by a seed. Each run is a separate process pinned to
    one core. Every finished run is appended to the CSV at once, and runs already
    in the CSV are skipped, so the script can be restarted. A progress file is
    rewritten after each run.

Inputs:
    ``--configs`` with ``--seeds`` per config (``prepare``); ``--sizes``,
    ``--solver-seeds``, ``--budget``, ``--checkpoints``, ``--cores`` (``run``).

Outputs:
    In ``--output``: ``full_problems/<trains>_<seed>.pkl`` and ``full_prepare.csv``;
    ``full_runs.csv`` and ``progress.txt``.

Example:
    python scripts/large_headroom_run.py prepare \
        --configs configs/scenarios/large_200_polished.yaml --seeds 6000-6014 \
        --output results/headroom_large
    python scripts/large_headroom_run.py run --output results/headroom_large
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import multiprocessing as mp
import os
import pickle
import random
import time
from pathlib import Path
from typing import Any

from rail_recovery.adapters.flatland.scenarios import (
    generate_disruption_scenario,
    load_scenario_config,
)
from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import InitialSolution, Neighbourhood, ReplanOrder, SearchMode
from rail_recovery.core.metrics import delay_at_budget
from rail_recovery.core.settings import SearchSettings

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
KEY = ("trains", "scenario_seed", "replan_order", "group_size", "solver_seed")


def prepare_job(config_path: str, seed: int, folder: str) -> dict[str, Any]:
    config = load_scenario_config(config_path)
    trains = config.environment.number_of_agents
    started = time.perf_counter()
    scenario = generate_disruption_scenario(config, seed)
    path = Path(folder) / "full_problems" / f"{trains}_{seed}.pkl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(scenario.problem))
    first = solve(
        scenario.problem,
        SearchSettings(group_size=1, max_iterations=0, seed=seed),
        InitialSolution.DELAY_PROPAGATION,
    )
    return {
        "trains": trains,
        "scenario_seed": scenario.seed,
        "slot_seed": seed,
        "generation_s": time.perf_counter() - started,
        "disruption_step": scenario.time_step,
        "active_trains": scenario.num_active_trains,
        "initial_delay": first.initial_delay,
        "first_plan_ok": first.success,
    }


def run_job(
    problem_path: str,
    order: str,
    size: int,
    solver_seed: int,
    budget: float,
    checkpoints: list[float],
) -> dict[str, Any]:
    started = time.perf_counter()
    problem = pickle.loads(Path(problem_path).read_bytes())
    trains, scenario_seed = (int(x) for x in Path(problem_path).stem.split("_"))
    settings = SearchSettings(
        group_size=size,
        time_budget_seconds=budget,
        seed=solver_seed,
        replan_order=ReplanOrder(order),
        neighbourhood=Neighbourhood.ADAPTIVE,
        mode=SearchMode.ORIGINAL,
    )
    result = solve(problem, settings, InitialSolution.DELAY_PROPAGATION)
    search = max(result.runtime_seconds - result.initial_solution_seconds, 1e-9)
    row: dict[str, Any] = {
        "trains": trains,
        "scenario_seed": scenario_seed,
        "replan_order": order,
        "group_size": size,
        "solver_seed": solver_seed,
        "success": result.success,
        "initial_delay": result.initial_delay,
        "final_delay": result.final_delay,
        "iterations": result.iterations,
        "accepted": result.accepted_iterations,
        "iters_per_s": result.iterations / search,
        "wall_s": time.perf_counter() - started,
    }
    for t in checkpoints:
        row[f"delay_{t:g}s"] = delay_at_budget(result.curve, t)
    return row


def _worker(func: Any, args: tuple[Any, ...], core: int, queue: Any) -> None:
    os.sched_setaffinity(0, {core})
    try:
        row = func(*args)
    except Exception as error:  # recorded, so one bad run does not stop the batch
        row = {"crash": repr(error)[:300], "args": repr(args)[:300]}
    row["core"] = core
    queue.put(row)


def run_pool(jobs: list[tuple[Any, tuple[Any, ...]]], cores: list[int], on_row: Any) -> None:
    ctx = mp.get_context("spawn")
    queue = ctx.Queue()
    free, running = list(cores), []
    pending = list(jobs)
    while pending or running:
        while pending and free:
            core = free.pop(0)
            func, args = pending.pop(0)
            proc = ctx.Process(target=_worker, args=(func, args, core, queue), daemon=True)
            proc.start()
            running.append((proc, core))
        try:
            row = queue.get(timeout=30)
        except Exception:  # no result yet: free the cores of processes that died silently
            for proc, core in list(running):
                if not proc.is_alive() and proc.exitcode != 0:
                    running.remove((proc, core))
                    free.append(core)
                    on_row({"crash": f"exit code {proc.exitcode}", "core": core})
            continue
        on_row(row)
        for proc, core in list(running):
            if core == row["core"]:
                proc.join()
                running.remove((proc, core))
                free.append(core)


def append_row(path: Path, row: dict[str, Any]) -> None:
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)
        handle.flush()


def parse_seeds(specs: list[str]) -> list[int]:
    seeds: list[int] = []
    for spec in specs:
        low, _, high = spec.partition("-")
        seeds.extend(range(int(low), int(high or low) + 1))
    return seeds


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["prepare", "run"])
    parser.add_argument("--configs", nargs="+", default=[])
    parser.add_argument("--seeds", nargs="+", default=[], help="a range per config: 6000-6014")
    parser.add_argument("--orders", nargs="+", default=["random"])
    parser.add_argument("--sizes", type=int, nargs="+", default=[8, 16, 32])
    parser.add_argument("--solver-seeds", type=int, nargs="+", default=[0, 1, 2, 3])
    parser.add_argument("--budget", type=float, default=60.0)
    parser.add_argument("--checkpoints", type=float, nargs="+", default=[5, 15, 30, 60])
    parser.add_argument("--cores", type=int, nargs="+", default=[0, 1, 2, 3])
    parser.add_argument("--order-seed", type=int, default=0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    if args.command == "prepare":
        jobs = []
        for config, spec in zip(args.configs, args.seeds, strict=True):
            trains = load_scenario_config(config).environment.number_of_agents
            for seed in parse_seeds([spec]):
                if not (out / "full_problems" / f"{trains}_{seed}.pkl").exists():
                    jobs.append((prepare_job, (config, seed, str(out))))
        run_pool(
            jobs,
            args.cores,
            lambda row: (append_row(out / "full_prepare.csv", row), print(row, flush=True)),
        )
    else:
        run_all(args, out)


def run_all(args: argparse.Namespace, out: Path) -> None:
    problems = sorted((out / "full_problems").glob("*.pkl"))
    jobs = [
        (str(p), o, g, s)
        for p in problems
        for o in args.orders
        for g in args.sizes
        for s in args.solver_seeds
    ]
    random.Random(args.order_seed).shuffle(jobs)
    csv_path, total = out / "full_runs.csv", len(jobs)
    done_keys: set[tuple[str, ...]] = set()
    if csv_path.exists():
        with csv_path.open(encoding="utf-8") as handle:
            done_keys = {
                tuple(str(r[k]) for k in KEY) for r in csv.DictReader(handle) if r.get("trains")
            }

    def key(job: tuple[str, str, int, int]) -> tuple[str, ...]:
        trains, seed = Path(job[0]).stem.split("_")
        return (trains, seed, job[1], str(job[2]), str(job[3]))

    todo = [j for j in jobs if key(j) not in done_keys]
    started = dt.datetime.now(IST)
    t0, count, base = time.perf_counter(), [0], total - len(todo)

    def on_row(row: dict[str, Any]) -> None:
        if "crash" in row:
            append_row(out / "full_crashes.csv", row)
        else:
            append_row(csv_path, row)
        count[0] += 1
        rate = (time.perf_counter() - t0) / count[0]
        finish = dt.datetime.now(IST) + dt.timedelta(seconds=rate * (len(todo) - count[0]))
        (out / "progress.txt").write_text(
            f"done {base + count[0]}/{total}, started {started:%H:%M} IST, "
            f"est. finish {finish:%H:%M} IST\n",
            encoding="utf-8",
        )

    (out / "progress.txt").write_text(
        f"done {base}/{total}, started {started:%H:%M} IST\n", encoding="utf-8"
    )
    run_pool([(run_job, (*j, args.budget, args.checkpoints)) for j in todo], args.cores, on_row)
    with (out / "progress.txt").open("a", encoding="utf-8") as handle:
        handle.write(f"FINISHED {dt.datetime.now(IST):%H:%M} IST\n")


if __name__ == "__main__":
    main()

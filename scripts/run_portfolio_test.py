"""Parallel portfolio test at equal CPU: k simultaneous size-16 runs per scenario.

Purpose:
    For each scenario, replicate and portfolio size k, start k independent
    size-16 MAPF-LNS runs with different seeds at the same moment, as separate
    processes, and record each run's total delay at the recording budgets. The
    portfolio's result at budget T is the best of its k runs at T. Runs are
    grouped into waves of whole portfolios (at most ``--max-procs`` processes);
    every process of a wave builds its solver input, waits at a barrier, and
    only then starts its timed run, so the k members really run concurrently.

Inputs:
    ``--config``: the sweep config whose scenarios to use (same seeds as part A).
    ``--ks``, ``--replicates``, ``--budgets``, ``--group-size``, ``--max-procs``.

Outputs:
    ``portfolio_runs.csv`` (one row per run and budget) in ``--output``.

Example:
    python scripts/run_portfolio_test.py --config configs/headroom_v02/sweep.yaml \
        --output results/headroom_v02
"""

from __future__ import annotations

import argparse
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd

from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import InitialSolution, RepairProblem
from rail_recovery.core.metrics import delay_at_budget
from rail_recovery.core.policies.fixed import FixedPolicy
from rail_recovery.experiments.common.splits import scenario_for_slot
from rail_recovery.experiments.sweep.config import SweepConfig, load_sweep_config

#: First solver seed of each portfolio size (seeds 10+; part A used 0-4).
SEED_START = {2: 10, 3: 20, 4: 40}


def make_problem(config: SweepConfig, index: int) -> tuple[int, RepairProblem] | None:
    seed, scenario = scenario_for_slot(
        config.scenario, config.base_seed, index, config.max_seed_attempts
    )
    return None if scenario is None or seed is None else (seed, scenario.problem)


def _member(
    job: dict[str, Any],
    problem: RepairProblem,
    policy: FixedPolicy,
    budgets: list[float],
    barrier: Any,
    queue: Any,
) -> None:
    settings = policy.search_settings(max(budgets), job["solver_seed"] + job["scenario_index"])
    barrier.wait()
    started = time.time()
    result = solve(problem, settings, InitialSolution.DELAY_PROPAGATION)
    if not result.success:
        raise RuntimeError(result.message)
    for budget in budgets:
        queue.put(
            {
                **job,
                "start_time": started,
                "time_budget_seconds": budget,
                "initial_delay": result.initial_delay,
                "total_delay": delay_at_budget(result.curve, budget),
                "run_iterations": result.iterations,
            }
        )


def run_wave(
    jobs: list[dict[str, Any]],
    problems: dict[int, RepairProblem],
    policy: FixedPolicy,
    budgets: list[float],
) -> list[dict[str, Any]]:
    ctx = mp.get_context("spawn")
    barrier, queue = ctx.Barrier(len(jobs)), ctx.Queue()
    procs = [
        ctx.Process(
            target=_member,
            args=(job, problems[job["scenario_index"]], policy, budgets, barrier, queue),
        )
        for job in jobs
    ]
    for proc in procs:
        proc.start()
    rows = [queue.get() for _ in range(len(jobs) * len(budgets))]
    for proc in procs:
        proc.join()
        if proc.exitcode != 0:
            raise RuntimeError(f"portfolio member failed with exit code {proc.exitcode}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ks", type=int, nargs="+", default=[2, 3])
    parser.add_argument("--replicates", type=int, default=3)
    parser.add_argument("--budgets", type=float, nargs="+", default=[5.0, 10.0])
    parser.add_argument("--group-size", type=int, default=16)
    parser.add_argument("--max-procs", type=int, default=16)
    args = parser.parse_args()
    config = load_sweep_config(args.config)
    policy = FixedPolicy(
        args.group_size, config.neighbourhood, config.replan_orders[0], config.mode
    )

    with ProcessPoolExecutor(max_workers=args.max_procs) as pool:
        made = list(
            pool.map(make_problem, [config] * config.num_scenarios, range(config.num_scenarios))
        )
    seeds = {i: m[0] for i, m in enumerate(made) if m is not None}
    problems = {i: m[1] for i, m in enumerate(made) if m is not None}

    rows: list[dict[str, Any]] = []
    started = time.perf_counter()
    for k in args.ks:
        groups = [
            [
                {
                    "k": k,
                    "replicate": r,
                    "member": j,
                    "scenario_index": i,
                    "scenario_seed": seeds[i],
                    "solver_seed": SEED_START[k] + r * k + j,
                }
                for j in range(k)
            ]
            for i in sorted(problems)
            for r in range(args.replicates)
        ]
        per_wave = args.max_procs // k
        for w in range(0, len(groups), per_wave):
            jobs = [job for group in groups[w : w + per_wave] for job in group]
            rows.extend(run_wave(jobs, problems, policy, args.budgets))
            print(
                f"k={k}: {min(w + per_wave, len(groups))}/{len(groups)} portfolios, "
                f"{time.perf_counter() - started:.0f} s",
                flush=True,
            )
    args.output.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows).sort_values(
        ["k", "scenario_index", "replicate", "member", "time_budget_seconds"]
    )
    frame.to_csv(args.output / "portfolio_runs.csv", index=False)


if __name__ == "__main__":
    main()

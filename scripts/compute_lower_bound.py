"""Lower bound on total delay: every train planned alone on the network.

Purpose:
    For each scenario, plan each active train with the existing space-time
    planner on an otherwise empty network (all other trains removed), starting
    from its state at the disruption, and read its delay with the same
    definition as ``total_delay``. The sum over trains is a lower bound on the
    total delay of any joint plan. Also records the free-flow arrivals that the
    solver itself uses as its delay reference, so the two can be compared.

Inputs:
    ``--config``: a sweep config (scenario family, base seed, count).
    ``--workers``: parallel processes.

Outputs:
    ``lower_bound.csv`` (one row per scenario) and ``lower_bound_trains.csv``
    (one row per train) in ``--output``.

Example:
    python scripts/compute_lower_bound.py --config configs/headroom_v02/sweep.yaml \
        --output results/headroom_v02 --workers 16
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import pandas as pd

from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import InitialSolution, TrainStatus
from rail_recovery.core.settings import SearchSettings
from rail_recovery.experiments.common.splits import scenario_for_slot
from rail_recovery.experiments.sweep.config import SweepConfig, load_sweep_config


def scenario_bound(config: SweepConfig, index: int) -> list[dict[str, Any]]:
    """Per-train delay of each active train of scenario ``index`` planned alone."""
    seed, scenario = scenario_for_slot(
        config.scenario, config.base_seed, index, config.max_seed_attempts
    )
    if scenario is None:
        return []
    problem = scenario.problem
    rows = []
    for train in problem.trains:
        if train.status is TrainStatus.DONE:
            continue
        alone = replace(problem, trains=(train,))
        settings = SearchSettings(group_size=1, max_iterations=0)
        result = solve(alone, settings, InitialSolution.PRIORITIZED_PLANNING)
        if not result.success:
            raise RuntimeError(f"Seed {seed}, train {train.handle}: {result.message}")
        path = result.paths[0]
        rows.append(
            {
                "scenario_index": index,
                "scenario_seed": seed,
                "train": train.handle,
                "alone_arrival": None if path is None else path.arrival_time,
                "free_flow_arrival": result.free_flow_arrivals[0],
                "alone_delay": result.final_delay,
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    config = load_sweep_config(args.config)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(scenario_bound, config, i) for i in range(config.num_scenarios)]
        rows = [row for future in futures for row in future.result()]
    trains = pd.DataFrame(rows)
    per_scenario = (
        trains.groupby(["scenario_index", "scenario_seed"])
        .agg(active_trains=("train", "count"), lower_bound=("alone_delay", "sum"))
        .reset_index()
    )
    args.output.mkdir(parents=True, exist_ok=True)
    trains.to_csv(args.output / "lower_bound_trains.csv", index=False)
    per_scenario.to_csv(args.output / "lower_bound.csv", index=False)
    print(per_scenario["lower_bound"].describe().to_string())


if __name__ == "__main__":
    main()

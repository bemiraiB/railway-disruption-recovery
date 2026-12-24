"""Make the good timetables that the recovery test starts from.

Purpose:
    A weak timetable hides the effect of a breakdown: a planner can win by
    improving the timetable instead of recovering. So every map first gets a
    long improvement run without any breakdown, and that plan is the timetable
    all methods are measured against.

Inputs:
    A scenario config, a seed and the number of 30-second improvement rounds.

Outputs:
    ``timetables/<trains>_<seed>.pkl``: a :class:`RepairProblem` whose
    reference paths are the timetable.

Example:
    >>> prepare_timetable("configs/scenarios/large_400_polished.yaml", 8700, "results/recovery")
    '400_8700: ready, delay against solo runs 41234 -> 11875'
"""

from __future__ import annotations

import pickle
from dataclasses import replace
from pathlib import Path

from rail_recovery.adapters.lns import solve_priced
from rail_recovery.core.domain import RepairProblem, TrainStatus
from rail_recovery.core.plan_check import find_plan_error
from rail_recovery.core.pricing import PricedRepairSettings
from rail_recovery.core.progress import follow_plan

ROUND_SECONDS = 30.0
DEFAULT_ROUNDS = 6
#: Extra steps of search horizon, so that long breakdowns still fit.
EXTRA_HORIZON = 600


def without_breakdowns(problem: RepairProblem) -> RepairProblem:
    """The same situation with every train on the map able to move at once."""
    soon = problem.current_time + 1
    return replace(
        problem,
        horizon=problem.horizon + EXTRA_HORIZON,
        trains=tuple(
            replace(train, earliest_move_time=min(soon, train.earliest_move_time))
            if train.status is TrainStatus.ON_MAP
            else train
            for train in problem.trains
        ),
    )


def improve_timetable(problem: RepairProblem, rounds: int) -> tuple[RepairProblem, list[int]]:
    """Improve the running plan for ``rounds`` rounds; returns it and the delay after each."""
    delays: list[int] = []
    for seed in range(rounds):
        result, _ = solve_priced(problem, PricedRepairSettings(ROUND_SECONDS, seed=seed))
        error = find_plan_error(problem, result.paths)
        if error:
            raise RuntimeError(f"invalid timetable: {error}")
        if not delays:
            delays.append(result.initial_delay)
        delays.append(result.final_delay)
        problem = follow_plan(problem, result.paths)
    return problem, delays


def prepare_timetable(
    scenario_config: str, seed: int, folder: str, rounds: int = DEFAULT_ROUNDS
) -> str:
    """Generate one map and its timetable; returns a status line."""
    from rail_recovery.adapters.flatland.scenarios import (
        ScenarioGenerationError,
        generate_disruption_scenario,
        load_scenario_config,
    )

    config = load_scenario_config(scenario_config)
    name = f"{config.environment.number_of_agents}_{seed}"
    path = Path(folder) / "timetables" / f"{name}.pkl"
    if path.exists():
        return f"{name}: already there"
    try:
        scenario = generate_disruption_scenario(config, seed)
    except ScenarioGenerationError as error:
        return f"{name}: dropped ({error})"
    timetable, delays = improve_timetable(without_breakdowns(scenario.problem), rounds)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(timetable))
    return f"{name}: ready, delay against solo runs {delays[0]} -> {delays[-1]}"

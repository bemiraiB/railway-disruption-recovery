"""Tests of the pricing loop (MAPF-ARP) and of the priced repair.

Purpose:
    Check that trains and robots end in valid plans, that the published method
    runs without our additions, that every addition can be switched on alone,
    that a plan is only replaced by a better one, and that the clash repair
    turns an unfinished plan into a valid one.

Inputs:
    A track with a passing loop, open grids and Flatland scenarios.

Outputs:
    Test pass or fail; plans are judged by ``core/plan_check.py``.

Example:
    pytest tests/adapters/test_resource_pricing.py
"""

from __future__ import annotations

import random
from dataclasses import replace
from itertools import pairwise

import numpy as np
import pytest
from tests.golden_cases import golden_problem

from rail_recovery import _lns_core as core
from rail_recovery.adapters.lns import solve_priced
from rail_recovery.adapters.movingai import GridMap, grid_transitions
from rail_recovery.core.domain import (
    RepairProblem,
    TrainPath,
    TrainSnapshot,
    TrainStatus,
    encode_state,
)
from rail_recovery.core.plan_check import find_plan_error
from rail_recovery.core.pricing import (
    PricedRepairSettings,
    PricedSearch,
    PricingSettings,
    PricingStart,
    StagnationRule,
)

NORTH, EAST, SOUTH, WEST = range(4)
PAPER = PricingSettings.paper()
TRAINS = PricingSettings.trains()


def track_with_loop(width: int = 12, left: int = 4, right: int = 7) -> np.ndarray:
    """An east-west track in row 0 with a passing loop in row 1."""
    masks = np.zeros((2, width, 4), dtype=np.uint8)
    for column in range(width):
        masks[0, column, EAST] = 1 << EAST if column < width - 1 else 0
        masks[0, column, WEST] = 1 << WEST if column > 0 else 0
    masks[0, left, EAST] |= 1 << SOUTH
    masks[0, right, WEST] |= 1 << SOUTH
    masks[0, left, NORTH] = 1 << WEST
    masks[0, right, NORTH] = 1 << EAST
    for column in range(left, right + 1):
        masks[1, column, EAST] = 1 << EAST if column < right else 1 << NORTH
        masks[1, column, WEST] = 1 << WEST if column > left else 1 << NORTH
    masks[1, left, SOUTH] = 1 << EAST
    masks[1, right, SOUTH] = 1 << WEST
    return masks.reshape(-1)


def opposing_trains() -> RepairProblem:
    """Two trains that must use the loop; the timetable lets the second one wait at its start."""
    width = 12
    east = [encode_state(0, column, EAST, width) for column in range(width)]
    west = [encode_state(0, column, WEST, width) for column in reversed(range(width))]
    trains = (
        TrainSnapshot(0, TrainStatus.OFF_MAP, width - 1, 1, entry_state=east[0],
                      reference_path=TrainPath(1, tuple(east))),
        TrainSnapshot(1, TrainStatus.OFF_MAP, 0, 1, entry_state=west[0],
                      reference_path=TrainPath(14, tuple(west))),
    )  # fmt: skip
    return RepairProblem(2, width, track_with_loop(width), 0, 100, trains)


@pytest.mark.parametrize("sections", [False, True])
@pytest.mark.parametrize("search", list(PricedSearch))
@pytest.mark.parametrize("start", list(PricingStart))
def test_head_on_trains_pass_in_the_loop(search, sections, start):
    problem = opposing_trains()
    pricing = replace(PAPER, starts=(start,), search=search, section_prices=sections)
    result, runs = solve_priced(problem, PricedRepairSettings(0.5, pricing))
    assert find_plan_error(problem, result.paths) is None
    assert result.initial_delay == 13
    assert runs[0].feasible
    if start is PricingStart.SCRATCH:
        # The best plan sends one train round the loop: 2 more steps, no waiting.
        assert runs[0].adopted
        assert runs[0].delay_after < 13
    else:
        assert runs[0].overloads_at_start == 0  # the timetable has no clash to solve
    assert result.final_delay == 2


VARIANTS = {
    "paper": PAPER,
    "paper_stagnation_text": replace(PAPER, stagnation_rule=StagnationRule.PAPER),
    "timetable_start": replace(PAPER, starts=(PricingStart.TIMETABLE,)),
    "interval_search": replace(PAPER, search=PricedSearch.INTERVAL),
    "section_prices": replace(PAPER, section_prices=True),
    "repair": replace(PAPER, max_rounds=0, repair_share=0.5),
    "trains": TRAINS,
}


@pytest.mark.sim
@pytest.mark.parametrize("name", list(VARIANTS))
def test_every_variant_gives_a_valid_and_no_worse_plan(name):
    pytest.importorskip("flatland")
    problem = golden_problem()
    for seed in range(3):
        settings = PricedRepairSettings(0.5, VARIANTS[name], seed=seed)
        result, runs = solve_priced(problem, settings)
        assert find_plan_error(problem, result.paths) is None
        assert result.final_delay <= result.initial_delay
        delays = [point.total_delay for point in result.curve]
        assert delays == sorted(delays, reverse=True)
        assert all(run.delay_after <= run.delay_before for run in runs)
        assert all(run.feasible for run in runs)


@pytest.mark.sim
def test_the_clash_repair_solves_what_the_prices_left():
    pytest.importorskip("flatland")
    problem = golden_problem()
    settings = PricedRepairSettings(0.5, VARIANTS["repair"])
    _, (run,) = solve_priced(problem, settings)
    assert run.rounds == 0
    assert run.overloads_at_end == run.overloads_at_start > 0
    assert run.repaired
    without = replace(VARIANTS["repair"], repair_share=0.0)
    result, (run,) = solve_priced(problem, PricedRepairSettings(0.5, without))
    assert not run.feasible and not run.adopted
    assert run.delay_after == run.delay_before
    assert find_plan_error(problem, result.paths) is None


def robots(seed: int, count: int, side: int = 8):
    rng = random.Random(seed)
    grid = np.ones((side, side), dtype=bool)
    grid[3, 2:6] = False
    free = [int(cell) for cell in np.flatnonzero(grid)]
    graph = core.RailGraph(side, side, grid_transitions(GridMap(grid)))
    starts, targets = rng.sample(free, count), rng.sample(free, count)
    agents = []
    for index in range(count):
        agent = core.AgentSpec()
        agent.id = index
        agent.status = core.AgentStatus.ON_MAP
        agent.current_state = starts[index] * 4
        agent.target_cell = targets[index]
        agent.earliest_move_time = 1
        agents.append(agent)
    return core.LnsSession(graph, agents, 0, 400, seed, True), starts, targets


@pytest.mark.parametrize("rule", list(core.StagnationRule.__members__))
def test_robots_that_stay_at_their_targets_get_a_first_plan(rule):
    solved = 0
    for seed in range(12):
        session, starts, targets = robots(seed, 24)
        request = core.PricingRequest()
        request.search = core.SearchKind.TIME_STEP
        request.stagnation_rule = core.StagnationRule.__members__[rule]
        request.max_seconds = 2.0
        result = session.run_pricing(request)
        if not result.feasible:
            continue
        solved += 1
        paths = [[state // 4 for state in path.states] for path in session.paths]
        last = max(map(len, paths))
        table = [path + [path[-1]] * (last - len(path)) for path in paths]
        assert [path[0] for path in table] == starts
        assert [path[-1] for path in table] == targets
        for now, then in pairwise(zip(*table, strict=True)):
            assert len(set(then)) == len(then)
            moves = {(a, b) for a, b in zip(now, then, strict=True) if a != b}
            assert not any((b, a) in moves for a, b in moves)
    assert solved >= 10


def test_bad_settings_are_rejected():
    for wrong in (
        {"starts": ()},
        {"base_price": 0.0},
        {"perturbation_scale": 0.9},
        {"replan_share": 0.0},
        {"repair_share": 1.0},
        {"max_rounds": -1},
    ):
        with pytest.raises(ValueError):
            PricingSettings(**wrong)
    with pytest.raises(ValueError):
        PricedRepairSettings(time_budget_seconds=0)
    with pytest.raises(ValueError):
        PricedRepairSettings(time_budget_seconds=1, group_size=0)

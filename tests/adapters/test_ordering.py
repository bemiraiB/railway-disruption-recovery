"""Tests of the train-order search.

Purpose:
    Check that it finds the best order on a small track, that its running
    times and orders always equal a full recalculation, that plans stay valid
    and never get worse, and that a plan with a ring of trains is handled.

Inputs:
    A track with a passing loop, a one-way ring and a Flatland scenario.

Outputs:
    Test pass or fail; plans are judged by ``core/plan_check.py``.

Example:
    pytest tests/adapters/test_ordering.py
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from tests.adapters.test_resource_pricing import opposing_trains
from tests.golden_cases import golden_problem
from tests.networks import EAST, NORTH, SOUTH, WEST, ring

from rail_recovery import _lns_core as core
from rail_recovery.adapters.lns import solve_priced
from rail_recovery.adapters.lns.conversion import build_rail_graph, to_core_agent
from rail_recovery.adapters.lns.pricing import to_core_ordering
from rail_recovery.core.domain import (
    RepairProblem,
    TrainPath,
    TrainSnapshot,
    TrainStatus,
    encode_state,
)
from rail_recovery.core.ordering import OrderingSettings
from rail_recovery.core.plan_check import find_plan_error
from rail_recovery.core.pricing import PricedRepairSettings, PricingSettings

CHECKED = OrderingSettings(self_check=True)


def ordered(problem: RepairProblem, settings: OrderingSettings, seed: int = 0, moves: int = 300):
    """Run only the order search, on the safe first plan."""
    graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    agents = [to_core_agent(train) for train in problem.trains]
    session = core.LnsSession(graph, agents, problem.current_time, problem.horizon, seed)
    session.initialize(core.InitialSolution.DELAY_PROPAGATION, 100_000)
    request = to_core_ordering(settings, 20.0)
    request.max_moves = moves
    result = session.run_ordering(request)
    paths = tuple(
        TrainPath(path.start_time, tuple(path.states)) if len(path) else None
        for path in session.paths
    )
    assert find_plan_error(problem, paths) is None
    assert result.delay_after == session.total_delay <= result.delay_before
    return result


def test_head_on_trains_pass_in_the_loop():
    result = ordered(opposing_trains(), CHECKED)
    assert result.delay_before == 13
    assert result.delay_after == 2


@pytest.mark.sim
@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize(
    "change",
    [
        {},
        {"order_share": 1.0, "reroute_share": 0.0},
        {"order_share": 0.0, "reroute_share": 1.0},
        {"order_share": 0.0, "reroute_share": 0.0, "group": 5},
        {"kick_share": 0.5},
    ],
)
def test_every_move_agrees_with_a_full_recalculation(change, seed):
    pytest.importorskip("flatland")
    result = ordered(golden_problem(), replace(CHECKED, **change), seed)
    assert result.moves > 0
    assert result.kept > 0


@pytest.mark.sim
def test_it_follows_the_prices_within_the_time_budget():
    pytest.importorskip("flatland")
    problem = golden_problem()
    settings = PricedRepairSettings(1.0, PricingSettings.trains(), ordering=CHECKED)
    result, _ = solve_priced(problem, settings)
    assert find_plan_error(problem, result.paths) is None
    assert result.final_delay <= result.initial_delay
    assert result.runtime_seconds < 1.5


def test_a_full_ring_of_trains_keeps_its_plan():
    loop = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
    into = [NORTH, EAST, EAST, SOUTH, SOUTH, WEST, WEST, NORTH]
    states = [encode_state(*cell, heading, 3) for cell, heading in zip(loop, into, strict=True)]
    trains = tuple(
        TrainSnapshot(
            index,
            TrainStatus.ON_MAP,
            states[(index + 4) % 8] // 4,
            1,
            current_state=states[index],
            reference_path=TrainPath(0, tuple(states[(index + k) % 8] for k in range(5))),
            reference_time=0,
        )
        for index in range(8)
    )
    # Nobody can move unless all move at once, so there is no plan without the rotation.
    result = ordered(RepairProblem(3, 3, ring(), 0, 100, trains), CHECKED)
    assert result.moves == 0


@pytest.mark.parametrize(
    "bad",
    [{"time_share": 0.0}, {"hot": 0.1}, {"order_share": 0.7}, {"group": 0}, {"push": -1}],
)
def test_bad_settings_are_rejected(bad):
    with pytest.raises(ValueError):
        OrderingSettings(**bad)

"""Tests of the C++ planner on small hand-made rail networks (no Flatland needed).

Purpose:
    Test the C++ planner through the one-shot solver on tiny hand-made networks.

Inputs:
    Corridor and ring networks from ``tests/networks.py``.

Outputs:
    Test pass or fail.

Example:
    pytest tests/adapters/test_solver.py
"""

import pytest
from tests.networks import EAST, NORTH, SOUTH, WEST, corridor, ring

from rail_recovery import _lns_core
from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import (
    InitialSolution,
    Neighbourhood,
    RepairProblem,
    ReplanOrder,
    TrainPath,
    TrainSnapshot,
    TrainStatus,
    decode_state,
    encode_state,
)
from rail_recovery.core.settings import SearchSettings


def test_state_encoding_round_trip():
    assert decode_state(encode_state(3, 5, WEST, 10), 10) == (3, 5, WEST)


def test_rail_graph_distances_on_corridor():
    graph = _lns_core.RailGraph(1, 5, corridor(5))
    distances = graph.distances_to(4)
    assert distances[encode_state(0, 0, EAST, 5)] == 4
    # Facing west at column 0 the train turns at the dead end first.
    assert distances[encode_state(0, 0, WEST, 5)] == 4
    assert distances[encode_state(0, 4, EAST, 5)] == 0


def test_single_train_takes_the_shortest_path():
    problem = RepairProblem(
        height=1,
        width=6,
        transitions=corridor(6),
        current_time=0,
        horizon=50,
        trains=(
            TrainSnapshot(
                0,
                TrainStatus.OFF_MAP,
                target_cell=5,
                earliest_move_time=3,
                entry_state=encode_state(0, 0, EAST, 6),
            ),
        ),
    )
    result = solve(
        problem,
        SearchSettings(group_size=1, max_iterations=0),
        InitialSolution.PRIORITIZED_PLANNING,
    )
    assert result.success
    path = result.paths[0]
    assert path.start_time == 3
    assert path.arrival_time == 8
    assert result.final_delay == 0
    assert result.free_flow_arrivals == (8,)


def test_following_train_is_delayed_not_collided():
    width = 6
    trains = tuple(
        TrainSnapshot(
            handle,
            TrainStatus.OFF_MAP,
            target_cell=5,
            earliest_move_time=1,
            entry_state=encode_state(0, 0, EAST, width),
        )
        for handle in range(2)
    )
    problem = RepairProblem(1, width, corridor(width), 0, 50, trains)
    result = solve(
        problem,
        SearchSettings(group_size=2, max_iterations=0),
        InitialSolution.PRIORITIZED_PLANNING,
    )
    first, second = result.paths
    assert {first.start_time, second.start_time} == {1, 2}
    occupied = {}
    for handle, path in enumerate(result.paths):
        for time in range(path.start_time, path.arrival_time + 1):
            key = (time, path.state_at(time) // 4)
            assert key not in occupied, f"trains {occupied.get(key)} and {handle} collide"
            occupied[key] = handle
    assert result.final_delay == 1


def test_head_on_trains_cannot_pass_on_a_single_track():
    width = 5
    trains = (
        TrainSnapshot(0, TrainStatus.ON_MAP, 4, 1, current_state=encode_state(0, 0, EAST, width)),
        TrainSnapshot(1, TrainStatus.ON_MAP, 0, 1, current_state=encode_state(0, 4, WEST, width)),
    )
    problem = RepairProblem(1, width, corridor(width), 0, 30, trains)
    result = solve(
        problem,
        SearchSettings(group_size=2, max_iterations=0),
        InitialSolution.PRIORITIZED_PLANNING,
    )
    assert not result.success


def test_delay_propagation_keeps_order_and_adds_breakdown_delay():
    width = 6
    leader = TrainPath(0, tuple(encode_state(0, c, EAST, width) for c in range(1, 6)))
    follower = TrainPath(0, tuple(encode_state(0, c, EAST, width) for c in range(0, 6)))
    trains = (
        # The leader broke down at time 0 and may move again at time 4.
        TrainSnapshot(
            0,
            TrainStatus.ON_MAP,
            5,
            earliest_move_time=4,
            current_state=leader.states[0],
            reference_path=leader,
            reference_time=0,
        ),
        TrainSnapshot(
            1,
            TrainStatus.ON_MAP,
            5,
            earliest_move_time=1,
            current_state=follower.states[0],
            reference_path=follower,
            reference_time=0,
        ),
    )
    problem = RepairProblem(1, width, corridor(width), 0, 40, trains)
    result = solve(problem, SearchSettings(group_size=2, max_iterations=0))
    assert result.success
    assert result.paths[0].arrival_time == 4 + 3
    # The follower stays behind the leader: one cell back, one step later.
    assert result.paths[1].arrival_time == result.paths[0].arrival_time + 1
    for time in range(0, result.paths[1].arrival_time):
        lead = result.paths[0].state_at(time)
        follow = result.paths[1].state_at(time)
        if lead is not None:
            assert follow // 4 < lead // 4


def test_delay_propagation_moves_a_closed_loop_of_trains_together():
    width = 3
    # State of a train in each loop cell, in clockwise order.
    loop = [
        encode_state(0, 0, NORTH, width),
        encode_state(0, 1, EAST, width),
        encode_state(0, 2, EAST, width),
        encode_state(1, 2, SOUTH, width),
        encode_state(2, 2, SOUTH, width),
        encode_state(2, 1, WEST, width),
        encode_state(2, 0, WEST, width),
        encode_state(1, 0, NORTH, width),
    ]
    # Every loop cell holds a train, and every train moves one cell forward at
    # time 1: a rotation, which Flatland allows and delay propagation must keep.
    trains = []
    for handle, current in enumerate(loop):
        following = loop[(handle + 1) % len(loop)]
        trains.append(
            TrainSnapshot(
                handle,
                TrainStatus.ON_MAP,
                target_cell=following // 4,
                earliest_move_time=1,
                current_state=current,
                reference_path=TrainPath(0, (current, following)),
                reference_time=0,
            )
        )
    problem = RepairProblem(3, width, ring(), 0, 20, tuple(trains))
    result = solve(problem, SearchSettings(group_size=1, max_iterations=0))
    assert result.success, result.message
    assert all(path.arrival_time == 1 for path in result.paths)


@pytest.mark.parametrize("neighbourhood", list(Neighbourhood))
@pytest.mark.parametrize("order", list(ReplanOrder))
def test_lns_never_makes_the_plan_worse(neighbourhood, order):
    width = 8
    trains = tuple(
        TrainSnapshot(
            handle,
            TrainStatus.OFF_MAP,
            target_cell=7,
            earliest_move_time=1 + handle,
            entry_state=encode_state(0, 0, EAST, width),
        )
        for handle in range(4)
    )
    problem = RepairProblem(1, width, corridor(width), 0, 60, trains)
    settings = SearchSettings(
        group_size=2, max_iterations=50, neighbourhood=neighbourhood, replan_order=order, seed=3
    )
    result = solve(problem, settings, InitialSolution.PRIORITIZED_PLANNING)
    assert result.success
    delays = [point.total_delay for point in result.curve]
    assert delays == sorted(delays, reverse=True)
    assert result.final_delay == delays[-1] <= result.initial_delay


def test_same_seed_gives_the_same_result():
    width = 8
    trains = tuple(
        TrainSnapshot(
            handle,
            TrainStatus.OFF_MAP,
            target_cell=7,
            earliest_move_time=1,
            entry_state=encode_state(0, 0, EAST, width),
        )
        for handle in range(3)
    )
    problem = RepairProblem(1, width, corridor(width), 0, 60, trains)
    settings = SearchSettings(group_size=2, max_iterations=30, seed=11)
    first = solve(problem, settings, InitialSolution.PRIORITIZED_PLANNING)
    second = solve(problem, settings, InitialSolution.PRIORITIZED_PLANNING)
    assert first.paths == second.paths
    assert first.final_delay == second.final_delay


def test_search_settings_validation():
    with pytest.raises(ValueError):
        SearchSettings(group_size=0, max_iterations=1)
    with pytest.raises(ValueError):
        SearchSettings(group_size=2)
    with pytest.raises(ValueError):
        SearchSettings(group_size=2, time_budget_seconds=-1)

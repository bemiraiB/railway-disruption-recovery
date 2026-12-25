"""Tests of safe-mix, its guarantee, and its rivals.

Purpose:
    Check that every method always returns a valid plan that is no worse than
    the safe plan: with one train or all trains broken down, with trains boxed
    in behind a breakdown, and with no time at all.

Inputs:
    A track with a passing loop, a corridor and a Flatland scenario.

Outputs:
    Test pass or fail; plans are judged by ``core/plan_check.py``.

Example:
    pytest tests/adapters/test_recovery.py
"""

from __future__ import annotations

import random

import pytest
from tests.adapters.test_resource_pricing import EAST, WEST, track_with_loop
from tests.golden_cases import golden_problem
from tests.networks import corridor

from rail_recovery import _lns_core as core
from rail_recovery.adapters.lns import build_rail_graph, solve_recovery
from rail_recovery.adapters.lns.conversion import to_core_agent
from rail_recovery.core.domain import (
    RepairProblem,
    TrainPath,
    TrainSnapshot,
    TrainStatus,
    encode_state,
)
from rail_recovery.core.ordering import OrderingSettings
from rail_recovery.core.plan_check import find_plan_error
from rail_recovery.core.progress import advance, break_down
from rail_recovery.core.recovery import HandoverSettings, RecoveryMethod, RecoverySettings

METHODS = {
    "safe_mix": {},
    "several_mixes": {"mixes": 4},
    "pushing": {"max_pushes": 3},
    "collision_start": {"max_pushes": 3, "patience": 20, "mixes": 2},
    "repeated": {"max_pushes": 3, "improve_share": 0.5},
    "no_walls": {"walls": False},
    "priced": {"method": RecoveryMethod.PRICED_SAFE_MIX},
    "lns2": {"method": RecoveryMethod.COLLISION_SEARCH},
    "partial": {"method": RecoveryMethod.PARTIAL_REPLAN},
    "push": {"method": RecoveryMethod.PUSH},
    "push_visit": {"method": RecoveryMethod.PUSH, "push_ban": "visit", "push_first_pass": False},
    "push_train": {"method": RecoveryMethod.PUSH, "push_ban": "train", "push_bounded": False},
    "mix_push": {"max_pushes": 3, "improve_share": 0.5, "improve_with_push": True},
    "safe_plan": {"method": RecoveryMethod.SAFE_PLAN},
    "fast_lns": {"method": RecoveryMethod.SAFE_PLAN, "fast_lns": True},
    "safe_mix_fast_lns": {"max_pushes": 3, "improve_share": 0.3, "fast_lns": True},
    "handover": {
        "max_pushes": 3,
        "improve_share": 0.3,
        "fast_lns": True,
        "handover": HandoverSettings(ordering=OrderingSettings(self_check=True)),
    },
    "lns_handover": {"method": RecoveryMethod.SAFE_PLAN, "handover": HandoverSettings()},
}


def recover(problem, name, seconds=0.1, seed=0):
    result, report = solve_recovery(problem, RecoverySettings(seconds, seed=seed, **METHODS[name]))
    assert find_plan_error(problem, result.paths) is None
    assert result.final_delay <= result.initial_delay
    assert report.delay_after <= report.delay_before
    return result, report


def waiting_behind_a_breakdown() -> RepairProblem:
    """Three trains in a row on a single track; the first one is broken down until step 30."""
    length = 12
    states = tuple(encode_state(0, column, EAST, length) for column in range(length))
    trains = tuple(
        TrainSnapshot(k, TrainStatus.ON_MAP, length - 1, 1, current_state=states[at],
                      reference_path=TrainPath(0, states[at:]), reference_time=0)
        for k, at in enumerate((6, 4, 2))
    )  # fmt: skip
    problem = RepairProblem(1, length, corridor(length), 0, 200, trains)
    return break_down(problem, [0], 30)


def broken_down_at_the_loop() -> RepairProblem:
    """A train stands on the straight track of the loop; one from the other side goes round."""
    width = 12
    east = tuple(encode_state(0, column, EAST, width) for column in range(width))
    west = tuple(encode_state(0, column, WEST, width) for column in reversed(range(width)))
    trains = (
        TrainSnapshot(0, TrainStatus.ON_MAP, width - 1, 1, current_state=east[5],
                      reference_path=TrainPath(0, east[5:]), reference_time=0),
        TrainSnapshot(1, TrainStatus.OFF_MAP, 0, 8, entry_state=west[0],
                      reference_path=TrainPath(8, west)),
    )  # fmt: skip
    problem = RepairProblem(2, width, track_with_loop(width), 0, 200, trains)
    return break_down(problem, [0], 60)


@pytest.mark.parametrize("name", list(METHODS))
def test_trains_boxed_in_behind_a_breakdown_wait(name):
    result, _ = recover(waiting_behind_a_breakdown(), name)
    # They close up while they wait; the first moves at step 30, the others right behind it.
    assert [path.arrival_time for path in result.paths] == [34, 35, 36]


@pytest.mark.parametrize("name", ["safe_mix", "pushing", "collision_start", "priced", "lns2"])
def test_a_train_goes_round_a_breakdown(name):
    result, report = recover(broken_down_at_the_loop(), name)
    assert report.adopted
    assert report.clashes_at_start == 1
    assert result.paths[1].arrival_time == 8 + 11 + 2  # the loop is 2 steps longer
    assert result.paths[0].arrival_time == 60 + 5  # and the broken train is not held up


def random_breakdown(seed: int) -> RepairProblem:
    """The Flatland scenario a few steps on, with 1 train to all trains broken down."""
    rng = random.Random(seed)
    problem = golden_problem()
    # The delay-propagation plan is the timetable: valid by construction.
    timetable, _ = solve_recovery(problem, RecoverySettings(0.01, RecoveryMethod.SAFE_PLAN))
    now = problem.current_time + rng.randrange(1, 40)
    later = advance(problem, timetable.paths, now)
    on_map = [train.handle for train in later.trains if train.status is TrainStatus.ON_MAP]
    hit = rng.sample(on_map, rng.randint(1, len(on_map))) if on_map else []
    return break_down(later, hit, now + rng.choice([5, 30, 100]))


@pytest.mark.sim
@pytest.mark.parametrize("name", list(METHODS))
def test_the_guarantee_holds_for_random_breakdowns(name):
    pytest.importorskip("flatland")
    locked = 0
    for seed in range(12):
        problem = random_breakdown(seed)
        for seconds in (1e-6, 0.03):  # with no time at all the safe plan is the answer
            _, report = recover(problem, name, seconds, seed)
            locked += report.safe_paths
    if name == "safe_mix":
        assert locked > 0  # the part that makes the guarantee was really used


@pytest.mark.sim
def test_repeated_safe_mix_improves_a_plan():
    pytest.importorskip("flatland")
    gained = 0
    for seed in range(6):
        problem = random_breakdown(seed)
        _, once = recover(problem, "pushing", 0.1, seed)
        _, repeated = recover(problem, "repeated", 0.1, seed)
        # Both start with the same mix, so repeating it can only help.
        assert repeated.delay_after <= once.delay_after
        gained += once.delay_after - repeated.delay_after
    assert gained > 0


@pytest.mark.sim
@pytest.mark.parametrize(("least_gain", "stalls"), [(0.0, False), (0.99, True)])
def test_handover_waits_for_a_stall_but_keeps_time_for_the_order_search(least_gain, stalls):
    pytest.importorskip("flatland")
    handover = HandoverSettings(least_gain, window_share=0.1, kept_share=0.4)
    settings = RecoverySettings(0.5, RecoveryMethod.SAFE_PLAN, handover=handover)
    problem = random_breakdown(3)
    result, report = solve_recovery(problem, settings)
    assert find_plan_error(problem, result.paths) is None
    assert result.final_delay <= report.delay_after
    delays = [point.total_delay for point in result.curve]
    assert delays == sorted(delays, reverse=True)
    if stalls:
        assert report.handed_over_at < 0.25
    else:
        assert 0.28 <= report.handed_over_at < 0.4


@pytest.mark.parametrize(
    "wrong", [{"least_gain": 1}, {"window_share": 0}, {"kept_share": 0}, {"kept_share": 1}]
)
def test_wrong_handover_settings_are_rejected(wrong):
    with pytest.raises(ValueError, match="must be in"):
        HandoverSettings(**wrong)


@pytest.mark.sim
def test_the_same_seed_gives_the_same_mix():
    pytest.importorskip("flatland")
    problem = random_breakdown(3)
    reports = [recover(problem, "several_mixes", 5.0, seed=4)[1] for _ in range(2)]
    assert reports[0].mixes == reports[1].mixes == 4
    assert reports[0].delay_after == reports[1].delay_after


@pytest.mark.sim
def test_lns_can_go_on_after_switching_the_search():
    pytest.importorskip("flatland")
    problem = random_breakdown(3)
    graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    agents = [to_core_agent(train) for train in problem.trains]
    session = core.LnsSession(graph, agents, problem.current_time, problem.horizon, 0)
    session.initialize(core.InitialSolution.DELAY_PROPAGATION, 2_000_000)
    delays = [session.total_delay]
    for search in (core.LnsSearch.INTERVAL, core.LnsSearch.TIME_STEP, core.LnsSearch.INTERVAL):
        request = core.SegmentRequest()
        request.search = search
        request.group_size = 4
        request.max_iterations = 40
        session.run(request)
        delays.append(session.total_delay)
    assert delays == sorted(delays, reverse=True)
    paths = [TrainPath(p.start_time, tuple(p.states)) if len(p) else None for p in session.paths]
    assert find_plan_error(problem, paths) is None


def test_invalid_requests_are_rejected():
    session = core.LnsSession(core.RailGraph(1, 12, corridor(12)), [], 0, 50, 0)
    with pytest.raises(RuntimeError, match="initialize"):
        session.run_recovery(core.RecoveryRequest())

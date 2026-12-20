"""Tests of the step-wise C++ LnsSession.

Purpose:
    Check that the session reproduces the one-shot solver, that a clone
    continues exactly like the original, and that segment limits and error
    cases behave as the contracts page specifies.

Inputs:
    The delayed smoke scenario from ``tests/golden_cases.py`` (needs
    Flatland) and a hand-made corridor problem.

Outputs:
    Test pass or fail.

Example:
    pytest tests/test_session.py
"""

import math

import pytest
from tests.golden_cases import golden_problem

from rail_recovery import _lns_core
from rail_recovery.adapters.lns.conversion import build_rail_graph, to_core_agent
from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import InitialSolution, Neighbourhood, ReplanOrder
from rail_recovery.core.settings import SearchSettings

EXPANSIONS = 2_000_000


def make_session(problem, seed=0):
    graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    agents = [to_core_agent(train) for train in problem.trains]
    return _lns_core.LnsSession(graph, agents, problem.current_time, problem.horizon, seed)


def request(group_size=4, iterations=-1, seconds=math.inf, order=_lns_core.ReplanOrder.RANDOM):
    req = _lns_core.SegmentRequest()
    req.group_size = group_size
    req.neighbourhood = _lns_core.NeighbourhoodStrategy.DELAY_BASED
    req.order = order
    req.max_iterations = iterations
    req.max_seconds = seconds
    req.stop_at_zero_delay = False
    return req


@pytest.fixture(scope="module")
def problem():
    pytest.importorskip("flatland")
    return golden_problem()


@pytest.mark.sim
def test_session_matches_one_shot_solve(problem):
    settings = SearchSettings(
        group_size=4,
        max_iterations=40,
        neighbourhood=Neighbourhood.DELAY_BASED,
        replan_order=ReplanOrder.RANDOM,
        seed=7,
        stop_at_zero_delay=False,
    )
    expected = solve(problem, settings, InitialSolution.DELAY_PROPAGATION)

    session = make_session(problem, seed=7)
    session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, EXPANSIONS)
    result = session.run(request(iterations=40))
    assert session.initial_delay == expected.initial_delay
    assert session.total_delay == expected.final_delay
    assert [p.iteration for p in result.improvements] == [p.iteration for p in expected.curve[1:]]


@pytest.mark.sim
def test_clone_continues_like_the_original(problem):
    session = make_session(problem, seed=3)
    session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, EXPANSIONS)
    session.run(request(iterations=10))

    clone = session.clone()
    assert clone.elapsed_seconds == session.elapsed_seconds
    first = session.run(request(group_size=8, iterations=20))
    second = clone.run(request(group_size=8, iterations=20))
    assert session.total_delay == clone.total_delay
    assert first.accepted == second.accepted
    assert [len(p) for p in session.paths] == [len(p) for p in clone.paths]


@pytest.mark.sim
def test_segments_respect_their_limits(problem):
    session = make_session(problem)
    session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, EXPANSIONS)
    assert session.run(request(seconds=0.0)).iterations == 0
    assert session.run(request(seconds=-1.0)).iterations == 0
    result = session.run(request(iterations=5))
    assert result.iterations == 5
    assert session.iterations == 5
    assert result.delay_after <= result.delay_before
    delays = session.train_delays
    assert sum(delays) == session.total_delay
    assert min(delays) >= 0


@pytest.mark.sim
def test_longest_route_first_runs(problem):
    session = make_session(problem)
    session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, EXPANSIONS)
    order = _lns_core.ReplanOrder.LONGEST_ROUTE_FIRST
    result = session.run(request(iterations=10, order=order))
    assert result.iterations == 10


@pytest.mark.sim
def test_run_before_initialize_and_double_initialize_raise(problem):
    session = make_session(problem)
    with pytest.raises(RuntimeError):
        session.run(request(iterations=1))
    session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, EXPANSIONS)
    with pytest.raises(RuntimeError):
        session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, EXPANSIONS)

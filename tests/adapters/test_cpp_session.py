"""Tests of the C++-backed ``CppLnsSession`` and a real controlled episode.

Purpose:
    Check that the adapter honours the ``SearchSession`` contract (limits,
    clone independence, status consistency) and that a controlled episode
    on a Flatland scenario runs and scores within its budget.

Inputs:
    The golden Flatland scenario from ``tests/golden_cases.py``.

Outputs:
    Test pass or fail (skipped without Flatland).

Example:
    pytest tests/adapters/test_cpp_session.py -m sim
"""

from __future__ import annotations

import pytest
from tests.golden_cases import golden_problem

from rail_recovery.adapters.lns.session import CppLnsSession
from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.episode import EpisodeConfig, run_episode
from rail_recovery.core.policies import FixedController, ThompsonBanditController
from rail_recovery.core.session import SegmentRequest

pytestmark = pytest.mark.sim


@pytest.fixture(scope="module")
def problem():
    pytest.importorskip("flatland")
    return golden_problem()


def test_iteration_limit_and_status(problem):
    session = CppLnsSession.create(problem, seed=0)
    start = session.status()
    outcome = session.run(SegmentRequest(Action(4), max_iterations=15))
    status = session.status()
    assert outcome.iterations == 15
    assert outcome.delay_before == start.total_delay
    assert outcome.delay_after == status.total_delay <= start.total_delay
    assert status.iterations == start.iterations + 15
    assert sum(status.train_delays) == status.total_delay
    assert all(p.total_delay >= status.total_delay for p in outcome.improvements)


def test_clone_is_independent_and_deterministic(problem):
    session = CppLnsSession.create(problem, seed=3)
    twin = session.clone()
    first = session.run(SegmentRequest(Action(8), max_iterations=20))
    second = twin.run(SegmentRequest(Action(8), max_iterations=20))
    assert first.delay_after == second.delay_after
    assert first.iterations == second.iterations
    assert session.status().iterations == twin.status().iterations == 20


def test_zero_seconds_runs_nothing(problem):
    session = CppLnsSession.create(problem)
    assert session.run(SegmentRequest(Action(4), max_seconds=0.0)).iterations == 0


def test_controlled_episode_on_flatland(problem):
    budget = 0.4
    space = ActionSpace.grid([4, 8, 16], ["random"])
    for controller in (FixedController(Action(8)), ThompsonBanditController(space)):
        result = run_episode(
            lambda: CppLnsSession.create(problem, seed=1),
            controller,
            EpisodeConfig(budget_seconds=budget, seed=1),
        )
        assert result.final_delay <= result.initial_delay
        assert all(p.elapsed_seconds >= 0 for p in result.curve)
        assert result.controller_seconds < 0.25 * budget  # generous: CI machines are noisy


def test_per_iteration_limit_is_checked_and_kept_by_clones(problem):
    with pytest.raises(ValueError):
        CppLnsSession.create(problem, replan_seconds=0.0)
    session = CppLnsSession.create(problem, seed=2, replan_seconds=1e-9)
    start = session.status().total_delay
    outcome = session.clone().run(SegmentRequest(Action(8), max_iterations=10))
    # With an almost-zero limit every group is abandoned, so nothing is kept.
    assert outcome.accepted == 0
    assert outcome.delay_after == start

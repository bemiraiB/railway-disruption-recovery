"""Tests of the fixed, budget-table, schedule and bandit controllers.

Purpose:
    Check action choice per budget, schedule fitting and its JSON format,
    and the bandit's reproducibility and reward credit.

Inputs:
    Hand-built budget tables and :class:`tests.fakes.FakeSession` episodes.

Outputs:
    Test pass or fail.

Example:
    pytest tests/core/test_controllers.py
"""

from __future__ import annotations

import pytest
from tests.fakes import FakeSession, VirtualClock

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.episode import EpisodeConfig, run_episode
from rail_recovery.core.observation import Observation
from rail_recovery.core.policies import (
    BudgetEntry,
    BudgetTable,
    BudgetTableController,
    EpisodeContext,
    ScheduleController,
    ThompsonBanditController,
    fit_schedule,
)
from rail_recovery.core.policies.bandit import segment_reward
from rail_recovery.core.session import SegmentOutcome, SessionStatus

STATUS = SessionStatus(100, 200, (100,), 1, 0.0, 0)
SPACE = ActionSpace.grid([2, 8, 32], ["random"])


def _table():
    return BudgetTable(
        (
            BudgetEntry(1.0, "g8-random", 329.0),
            BudgetEntry(10.0, "g16-random", 290.0),
        )
    )


def _run(controller, budget=0.05, seed=0):
    clock = VirtualClock()
    return run_episode(
        lambda: FakeSession(clock=clock),
        controller,
        EpisodeConfig(budget_seconds=budget, seed=seed),
        clock=clock,
    )


def test_budget_table_controller_uses_nearest_budget():
    controller = BudgetTableController(_table())
    controller.reset(EpisodeContext(budget_seconds=2.0, epochs=8))
    assert controller.act(Observation(2.0, 2.0, 0, 8, STATUS)).action == Action(8)
    controller.reset(EpisodeContext(budget_seconds=5.0, epochs=8))
    assert controller.act(Observation(5.0, 5.0, 0, 8, STATUS)).action == Action(16)


def test_fit_schedule_improves_and_never_gets_worse():
    def evaluate(schedule):
        return _run(ScheduleController({0.05: schedule})).final_delay

    base = Action(2)
    start = evaluate((base,) * 8)
    best, score = fit_schedule(evaluate, SPACE, base=base, epochs=8)
    assert len(best) == 8
    assert score <= start
    assert score < start  # the fake rewards larger groups


def test_fit_schedule_keeps_base_on_ties():
    best, score = fit_schedule(lambda s: 1.0, SPACE, base=Action(8), epochs=3)
    assert best == (Action(8),) * 3
    assert score == 1.0


def test_schedule_round_trip(tmp_path):
    controller = ScheduleController({1.0: (Action(8), Action(16)), 10.0: (Action(16), Action(32))})
    path = controller.save(tmp_path / "schedule.json")
    loaded = ScheduleController.load(path)
    assert loaded.schedules == controller.schedules
    assert loaded.epochs == 2
    loaded.reset(EpisodeContext(budget_seconds=8.0, epochs=2))
    assert loaded.act(Observation(8.0, 4.0, 1, 2, STATUS)).action == Action(32)


def test_schedule_rejects_uneven_lengths():
    with pytest.raises(ValueError):
        ScheduleController({1.0: (Action(8),), 5.0: (Action(8), Action(16))})


def test_bandit_is_reproducible_and_stays_in_space():
    first = _run(ThompsonBanditController(SPACE), seed=4)
    second = _run(ThompsonBanditController(SPACE), seed=4)
    assert first.decisions == second.decisions
    assert all(Action.parse(d.action) in SPACE for d in first.decisions)


def test_bandit_credits_reward_to_the_arm_that_ran():
    bandit = ThompsonBanditController(SPACE)
    bandit.reset(EpisodeContext(budget_seconds=1.0, epochs=8, seed=0))
    outcome = SegmentOutcome(10, 3, 0, 100, 80, 0.5)
    bandit.observe(Observation(1.0, 0.5, 1, 8, STATUS, Action(8), outcome))
    assert bandit.arms[Action(8)].count == 1
    assert bandit.arms[Action(8)].total == pytest.approx(segment_reward(outcome, 200))
    assert bandit.arms[Action(2)].count == 0


def test_bandit_two_levels_with_several_orders():
    space = ActionSpace.grid([4, 8], ["random", "most_delayed_first"])
    bandit = ThompsonBanditController(space, prior_means={"g8-most_delayed_first": 5.0})
    bandit.reset(EpisodeContext(budget_seconds=1.0, epochs=8, seed=1))
    assert len(bandit.order_arms) == 2
    choice = bandit.act(Observation(1.0, 1.0, 0, 8, STATUS)).action
    assert choice == Action.parse("g8-most_delayed_first")


def test_segment_reward_guards_zero_time_and_delay():
    outcome = SegmentOutcome(1, 1, 0, 10, 5, 0.0)
    assert segment_reward(outcome, 0) == pytest.approx(5 / 1e-3)

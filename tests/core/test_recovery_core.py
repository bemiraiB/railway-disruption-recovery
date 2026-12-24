"""Tests of moving a problem forward in time, breakdowns, and added lateness.

Purpose:
    Check the pure functions the recovery test is built on.

Inputs:
    A corridor with two trains that follow each other.

Outputs:
    Test pass or fail.

Example:
    pytest tests/core/test_recovery_core.py
"""

from __future__ import annotations

import pytest
from tests.networks import EAST, corridor

from rail_recovery.core.domain import (
    RepairProblem,
    TrainPath,
    TrainSnapshot,
    TrainStatus,
    encode_state,
)
from rail_recovery.core.lateness import added_lateness
from rail_recovery.core.progress import advance, break_down, follow_plan
from rail_recovery.core.recovery import RecoverySettings

LENGTH = 6
STATES = tuple(encode_state(0, column, EAST, LENGTH) for column in range(LENGTH))


def followers() -> RepairProblem:
    """Train 0 enters at step 1 and train 1 at step 4; both run east without a stop."""
    trains = tuple(
        TrainSnapshot(k, TrainStatus.OFF_MAP, LENGTH - 1, start, entry_state=STATES[0],
                      reference_path=TrainPath(start, STATES))
        for k, start in enumerate((1, 4))
    )  # fmt: skip
    return RepairProblem(1, LENGTH, corridor(LENGTH), 0, 60, trains)


def reference_paths(problem):
    return [train.reference_path for train in problem.trains]


def test_advance_moves_every_train_along_its_plan():
    problem = followers()
    later = advance(problem, reference_paths(problem), 3)
    first, second = later.trains
    assert later.current_time == 3
    assert (first.status, first.current_state) == (TrainStatus.ON_MAP, STATES[2])
    assert first.reference_time == 3
    assert first.earliest_move_time == 4
    assert second.status is TrainStatus.OFF_MAP
    assert second.earliest_move_time == 4
    assert advance(problem, reference_paths(problem), 6).trains[0].status is TrainStatus.DONE
    with pytest.raises(ValueError, match="before the current time"):
        advance(later, reference_paths(later), 1)


def test_break_down_stops_only_the_trains_hit():
    problem = advance(followers(), reference_paths(followers()), 3)
    broken = break_down(problem, [0], 20)
    assert [train.earliest_move_time for train in broken.trains] == [20, 4]
    with pytest.raises(ValueError, match="unknown trains"):
        break_down(problem, [7], 20)


def test_follow_plan_replaces_the_running_plan():
    problem = followers()
    slower = [TrainPath(2, STATES), TrainPath(5, STATES)]
    updated = follow_plan(problem, slower)
    assert reference_paths(updated) == slower
    with pytest.raises(ValueError, match="no path"):
        follow_plan(problem, [slower[0], None])
    with pytest.raises(ValueError, match="2 trains"):
        follow_plan(problem, slower[:1])


def test_early_trains_do_not_cancel_late_ones():
    problem = followers()
    result = added_lateness(problem, [TrainPath(4, STATES), TrainPath(2, STATES)], broken=[0])
    assert (result.late, result.net, result.broken) == (3, 1, 3)
    assert (result.knock_on, result.late_trains, result.running) == (0, 1, 2)
    assert added_lateness(problem, reference_paths(problem)).late == 0


@pytest.mark.parametrize(
    "options",
    [{"time_budget_seconds": 0}, {"mixes": 0}, {"max_pushes": -1}, {"patience": -1},
     {"method_share": 0}, {"mix_every_share": 2}, {"group_size": 0},
     {"improve_share": 1.5}, {"lowest_price": 0}, {"lowest_price": 9, "highest_price": 3}],
)  # fmt: skip
def test_settings_out_of_range_are_rejected(options):
    with pytest.raises(ValueError):
        RecoverySettings(**{"time_budget_seconds": 1.0, **options})

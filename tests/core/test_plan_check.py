"""Tests of the independent plan check.

Purpose:
    Check that a valid plan passes and that every kind of broken plan is
    caught, since the comparison of methods relies on this check.

Inputs:
    Hand-written plans on a short corridor.

Outputs:
    Test pass or fail.

Example:
    pytest tests/core/test_plan_check.py
"""

from __future__ import annotations

import pytest
from tests.networks import EAST, WEST, corridor

from rail_recovery.core.domain import RepairProblem, TrainPath, TrainSnapshot, TrainStatus
from rail_recovery.core.plan_check import find_plan_error


def east(*columns):
    return tuple(column * 4 + EAST for column in columns)


def west(*columns):
    return tuple(column * 4 + WEST for column in columns)


TRAINS = (
    TrainSnapshot(0, TrainStatus.ON_MAP, 5, earliest_move_time=2, current_state=east(1)[0]),
    TrainSnapshot(1, TrainStatus.OFF_MAP, 5, earliest_move_time=1, entry_state=east(0)[0]),
    TrainSnapshot(2, TrainStatus.DONE, 3, earliest_move_time=0),
)
PROBLEM = RepairProblem(1, 6, corridor(6), 0, 50, TRAINS)
FIRST = TrainPath(0, east(1, 1, 2, 3, 4, 5))
SECOND = TrainPath(2, east(0, 1, 2, 3, 4, 5))


def test_a_valid_plan_passes():
    assert find_plan_error(PROBLEM, (FIRST, SECOND, None)) is None


@pytest.mark.parametrize(
    ("first", "second", "message"),
    [
        (None, SECOND, "no path"),
        (TrainPath(1, FIRST.states), SECOND, "where it stands"),
        (TrainPath(0, east(1, 2, 3, 4, 5)), SECOND, "broken down"),
        (TrainPath(0, east(1, 1, 3, 4, 5)), SECOND, "jumps"),
        (TrainPath(0, east(1, 1, 2, 3, 4)), SECOND, "target"),
        (TrainPath(0, (*east(1, 1, 2), *west(1), *east(2, 3, 4, 5))), SECOND, "no track"),
        (FIRST, TrainPath(0, SECOND.states), "too early"),
        (FIRST, TrainPath(2, east(1, 2, 3, 4, 5)), "wrong place"),
        (TrainPath(0, east(1, 1, 1, 2, 3, 4, 5)), TrainPath(1, SECOND.states), "share cell"),
    ],
)
def test_a_broken_plan_is_caught(first, second, message):
    error = find_plan_error(PROBLEM, (first, second, None))
    assert error is not None and message in error


def test_trains_that_swap_places_are_caught():
    trains = (
        TrainSnapshot(0, TrainStatus.ON_MAP, 3, 0, current_state=east(2)[0]),
        TrainSnapshot(1, TrainStatus.ON_MAP, 2, 0, current_state=west(3)[0]),
    )
    problem = RepairProblem(1, 6, corridor(6), 0, 50, trains)
    error = find_plan_error(problem, (TrainPath(0, east(2, 3)), TrainPath(0, west(3, 2))))
    assert error is not None and "swap" in error

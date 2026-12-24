"""Move a replanning problem forward in time along a plan.

Purpose:
    Answer "what does the planner see if everybody follows this plan until
    step ``time``?" and "what if some trains then break down?". Both are pure
    functions, so experiments can build a disruption without a simulator.

Inputs:
    A :class:`RepairProblem`, one path (or ``None``) per train, a time step, and
    for breakdowns the trains hit and the step they are repaired at.

Outputs:
    A new :class:`RepairProblem`; the input is unchanged.

Example:
    >>> later = advance(problem, timetable, time=120)
    >>> broken = break_down(later, trains=[3, 7], repaired_at=220)
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import replace

from rail_recovery.core.domain import RepairProblem, TrainPath, TrainSnapshot, TrainStatus


def follow_plan(problem: RepairProblem, paths: Sequence[TrainPath | None]) -> RepairProblem:
    """The same problem with ``paths`` as the plan that is running."""
    if len(paths) != len(problem.trains):
        raise ValueError(f"{len(paths)} paths for {len(problem.trains)} trains")
    trains = []
    for train, path in zip(problem.trains, paths, strict=True):
        if train.status is TrainStatus.DONE:
            trains.append(train)
            continue
        if path is None:
            raise ValueError(f"train {train.handle} has no path to follow")
        on_map = train.status is TrainStatus.ON_MAP
        time = problem.current_time if on_map else -1
        trains.append(replace(train, reference_path=path, reference_time=time))
    return replace(problem, trains=tuple(trains))


def _advance_train(train: TrainSnapshot, path: TrainPath | None, time: int) -> TrainSnapshot:
    if train.status is TrainStatus.DONE or path is None or path.arrival_time <= time:
        return replace(train, status=TrainStatus.DONE, reference_path=None, reference_time=-1)
    earliest = max(time + 1, train.earliest_move_time)
    state = path.state_at(time)
    if state is None:
        return replace(
            train,
            status=TrainStatus.OFF_MAP,
            earliest_move_time=earliest,
            reference_path=path,
            reference_time=-1,
        )
    return replace(
        train,
        status=TrainStatus.ON_MAP,
        current_state=state,
        earliest_move_time=earliest,
        reference_path=path,
        reference_time=time,
    )


def advance(problem: RepairProblem, paths: Sequence[TrainPath | None], time: int) -> RepairProblem:
    """The situation at step ``time`` when every train follows ``paths`` until then."""
    if time < problem.current_time:
        raise ValueError(f"time {time} is before the current time {problem.current_time}")
    trains = tuple(
        _advance_train(train, path, time) for train, path in zip(problem.trains, paths, strict=True)
    )
    return replace(
        problem, current_time=time, horizon=max(problem.horizon, time + 1), trains=trains
    )


def break_down(problem: RepairProblem, trains: Collection[int], repaired_at: int) -> RepairProblem:
    """The same situation with ``trains`` unable to move before step ``repaired_at``."""
    hit = set(trains)
    unknown = hit - {train.handle for train in problem.trains}
    if unknown:
        raise ValueError(f"unknown trains: {sorted(unknown)}")
    return replace(
        problem,
        trains=tuple(
            replace(train, earliest_move_time=max(repaired_at, train.earliest_move_time))
            if train.handle in hit
            else train
            for train in problem.trains
        ),
    )

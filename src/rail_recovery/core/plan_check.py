"""An independent check that a train plan can really run.

Purpose:
    Check a plan against the rules of the railway without using any code of
    the planner: one train per cell, no swaps, only moves the track allows,
    the right start, no movement during a breakdown, and arrival at the target.

Inputs:
    A :class:`RepairProblem` and one path (or ``None``) per train.

Outputs:
    ``None`` for a valid plan, otherwise a sentence naming the first broken rule.

Example:
    >>> find_plan_error(problem, result.paths) is None
    True
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from numpy.typing import NDArray

from rail_recovery.core.domain import (
    NUM_HEADINGS,
    RepairProblem,
    TrainPath,
    TrainSnapshot,
    TrainStatus,
)

_STEP = {0: (-1, 0), 1: (0, 1), 2: (1, 0), 3: (0, -1)}


def _start_error(problem: RepairProblem, train: TrainSnapshot, path: TrainPath) -> str | None:
    if train.status is TrainStatus.ON_MAP:
        if path.start_time != problem.current_time or path.states[0] != train.current_state:
            return "does not start where it stands"
    elif path.states[0] != train.entry_state:
        return "enters the map at the wrong place"
    elif path.start_time <= problem.current_time or path.start_time < train.earliest_move_time:
        return "enters the map too early"
    if path.states[-1] // NUM_HEADINGS != train.target_cell:
        return "does not end at its target"
    return None


def _track_error(
    masks: NDArray[Any], width: int, train: TrainSnapshot, path: TrainPath
) -> str | None:
    for step in range(1, len(path.states)):
        before, state = path.states[step - 1], path.states[step]
        if before == state:
            continue
        heading = state % NUM_HEADINGS
        row, column = divmod(before // NUM_HEADINGS, width)
        down, right = _STEP[heading]
        if (row + down) * width + column + right != state // NUM_HEADINGS:
            return f"jumps from {before} to {state}"
        if not int(masks[before]) & (1 << heading):
            return f"has no track from {before} to {state}"
        if path.start_time + step < train.earliest_move_time:
            return "moves while it is broken down"
    return None


def find_plan_error(problem: RepairProblem, paths: Sequence[TrainPath | None]) -> str | None:
    """Return the first broken rule of the plan, or ``None`` when it can run."""
    if len(paths) != len(problem.trains):
        return f"{len(paths)} paths for {len(problem.trains)} trains"
    masks = problem.transitions.reshape(-1)
    users: dict[tuple[int, int], int] = {}
    moves: dict[tuple[int, int, int], int] = {}
    for train, path in zip(problem.trains, paths, strict=True):
        if train.status is TrainStatus.DONE:
            continue
        if path is None or not path.states:
            return f"train {train.handle} has no path"
        error = _start_error(problem, train, path) or _track_error(
            masks, problem.width, train, path
        )
        if error:
            return f"train {train.handle} {error}"
        for step, state in enumerate(path.states):
            time, cell = path.start_time + step, state // NUM_HEADINGS
            other = users.setdefault((time, cell), train.handle)
            if other != train.handle:
                return f"trains {other} and {train.handle} share cell {cell} at {time}"
            before = path.states[step - 1] // NUM_HEADINGS if step else cell
            if before != cell:
                moves[(time, before, cell)] = train.handle
    for (time, before, cell), handle in moves.items():
        if (time, cell, before) in moves:
            return f"trains {handle} and {moves[(time, cell, before)]} swap places at {time}"
    return None

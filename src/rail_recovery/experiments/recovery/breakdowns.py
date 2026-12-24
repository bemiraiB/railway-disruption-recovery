"""Breakdowns for the recovery test: some running trains stop for a while.

Purpose:
    Turn a saved timetable into a disruption. Everybody follows the timetable
    for ``wait_steps``; then ``trains`` trains that are on the map break down
    for ``steps`` time steps. Which trains are hit depends only on the map's
    seed, so every method gets the same breakdown.

Inputs:
    A timetable from :mod:`timetables`, its seed and a :class:`Breakdown`.

Outputs:
    The :class:`RepairProblem` at the moment of the breakdown and the handles of
    the trains that broke down.

Example:
    >>> problem, hit = start_breakdown(timetable, 8700, Breakdown("big", trains=5, steps=100))
    >>> len(hit)
    5
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from rail_recovery.core.domain import RepairProblem, TrainStatus
from rail_recovery.core.progress import advance, break_down


@dataclass(frozen=True)
class Breakdown:
    """How many trains stop, for how long, and when."""

    name: str
    trains: int
    steps: int
    wait_steps: int = 100

    def __post_init__(self) -> None:
        if self.trains < 1 or self.steps < 1 or self.wait_steps < 0:
            raise ValueError(f"invalid breakdown {self}")


def start_breakdown(
    timetable: RepairProblem, seed: int, breakdown: Breakdown
) -> tuple[RepairProblem, tuple[int, ...]]:
    """The situation right after the breakdown, and the trains that are hit."""
    now = timetable.current_time + breakdown.wait_steps
    running = advance(timetable, [train.reference_path for train in timetable.trains], now)
    on_map = [t.handle for t in running.trains if t.status is TrainStatus.ON_MAP]
    if not on_map:
        raise ValueError(f"seed {seed}: no train is on the map at step {now}")
    hit = tuple(sorted(random.Random(seed).sample(on_map, min(breakdown.trains, len(on_map)))))
    return break_down(running, hit, now + breakdown.steps), hit

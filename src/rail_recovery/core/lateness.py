"""Lateness that a breakdown adds, measured against the timetable.

Purpose:
    Score a repair by what the breakdown caused and nothing else. Every train
    that was still running when the breakdown happened is compared with its
    arrival in the timetable; delay the timetable already contained does not
    count.

Inputs:
    The :class:`RepairProblem` at the moment of the breakdown, whose reference
    paths are the timetable, and the repaired paths by train index.

Outputs:
    An :class:`AddedLateness`.

Example:
    >>> added_lateness(problem, result.paths).late
    9977
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from rail_recovery.core.domain import RepairProblem, TrainPath, TrainStatus


@dataclass(frozen=True)
class AddedLateness:
    """Time steps the repaired plan arrives after the timetable, summed over trains."""

    late: int  # trains that arrive after their timetable; early ones count as zero
    net: int  # the same, with early arrivals subtracted
    broken: int  # the part of ``late`` of the trains that broke down
    late_trains: int
    running: int  # trains compared

    @property
    def knock_on(self) -> int:
        """Lateness of the trains that did not break down themselves."""
        return self.late - self.broken


def added_lateness(
    problem: RepairProblem, paths: Sequence[TrainPath | None], broken: Collection[int] = ()
) -> AddedLateness:
    """Compare ``paths`` with the timetable in ``problem``; ``broken`` lists train handles."""
    late = net = own = late_trains = running = 0
    for train, path in zip(problem.trains, paths, strict=True):
        if train.status is TrainStatus.DONE:
            continue
        if path is None or train.reference_path is None:
            raise ValueError(f"train {train.handle} has no path or no timetable")
        difference = path.arrival_time - train.reference_path.arrival_time
        running += 1
        net += difference
        if difference > 0:
            late += difference
            late_trains += 1
            own += difference if train.handle in broken else 0
    return AddedLateness(late, net, own, late_trains, running)

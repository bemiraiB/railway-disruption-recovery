"""Route repair until it stalls, then the train-order search, on the C++ core.

Purpose:
    Spend the end of a time budget where it still helps. LNS runs in short
    windows. Once a window removes less than a small share of the lateness that
    is left, or only the time kept for it remains, the train-order search takes
    over until the budget is used up.

Inputs:
    A session that holds a valid plan, the LNS request, :class:`HandoverSettings`,
    the time budget and the delay of the running timetable.

Outputs:
    The LNS counts summed over all windows and the moment of the handover. The
    session holds the best plan found, never a worse one.

Example:
    >>> stages = repair_then_order(session, request, HandoverSettings(), 10.0, timetable_delay)
    >>> stages.handed_over_at <= 10.0
    True
"""

from __future__ import annotations

from dataclasses import dataclass

import rail_recovery._lns_core as _lns_core
from rail_recovery.adapters.lns.pricing import to_core_ordering
from rail_recovery.core.domain import AnytimePoint
from rail_recovery.core.recovery import HandoverSettings


@dataclass(frozen=True)
class Stages:
    """What the two stages did."""

    iterations: int
    accepted: int
    failed: int
    improvements: tuple[AnytimePoint, ...]
    handed_over_at: float


def repair_then_order(
    session: _lns_core.LnsSession,
    request: _lns_core.SegmentRequest,
    settings: HandoverSettings,
    budget: float,
    timetable_delay: int,
) -> Stages:
    """Run LNS until it stalls, then the order search until ``budget`` is used up."""
    latest = (1.0 - settings.kept_share) * budget
    iterations = accepted = failed = 0
    curve: list[AnytimePoint] = []
    before = session.total_delay
    while before > 0 and session.elapsed_seconds < latest:
        request.max_seconds = min(settings.window_share * budget, latest - session.elapsed_seconds)
        lns = session.run(request)
        curve.extend(
            AnytimePoint(point.elapsed_seconds, iterations + point.iteration, point.total_delay)
            for point in lns.improvements
        )
        iterations += lns.iterations
        accepted += lns.accepted
        failed += lns.failed
        now = session.total_delay
        if before - now < settings.least_gain * max(1, now - timetable_delay):
            break
        before = now
    handed_over_at = session.elapsed_seconds
    left = budget - handed_over_at
    if session.total_delay > 0 and left > 0:
        session.run_ordering(to_core_ordering(settings.ordering, left))
        curve.append(AnytimePoint(session.elapsed_seconds, iterations, session.total_delay))
    return Stages(iterations, accepted, failed, tuple(curve), handed_over_at)

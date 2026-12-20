"""The search-session port: what the core needs from any step-wise LNS solver.

Purpose:
    Define the interface (a ``Protocol``) through which controllers and the
    episode loop drive a search, and the plain value types that cross it, so
    the core never imports the C++ module. The C++ adapter and the test fake
    both implement :class:`SearchSession`.

Inputs:
    A :class:`SegmentRequest`: which action to run and for how long.

Outputs:
    :class:`SegmentOutcome` per segment and :class:`SessionStatus` snapshots.

Example:
    >>> request = SegmentRequest(Action(8), max_seconds=0.125)
    >>> outcome = session.run(request)
    >>> outcome.delay_after <= outcome.delay_before
    True
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from rail_recovery.core.actions import Action
from rail_recovery.core.domain import AnytimePoint


@dataclass(frozen=True)
class SegmentRequest:
    """Run ``action`` until ``max_seconds`` or ``max_iterations`` (``None`` = no limit)."""

    action: Action
    max_seconds: float | None = None
    max_iterations: int | None = None


@dataclass(frozen=True)
class SegmentOutcome:
    """What one segment did; improvement times are on the session clock."""

    iterations: int
    accepted: int
    failed: int
    delay_before: int
    delay_after: int
    seconds: float
    improvements: tuple[AnytimePoint, ...] = ()

    @property
    def improved(self) -> bool:
        """True when the segment lowered total delay."""
        return self.delay_after < self.delay_before


@dataclass(frozen=True)
class SessionStatus:
    """The session's state between segments."""

    total_delay: int
    initial_delay: int
    train_delays: tuple[int, ...]
    num_active: int
    elapsed_seconds: float
    iterations: int


class SearchSession(Protocol):
    """A step-wise anytime search over one replanning problem."""

    def run(self, request: SegmentRequest) -> SegmentOutcome:
        """Run LNS iterations with one action until a limit is reached."""
        ...

    def clone(self) -> SearchSession:
        """Return an independent copy that continues from the same state."""
        ...

    def reseed(self, seed: int) -> None:
        """Replace the random generator."""
        ...

    def status(self) -> SessionStatus:
        """Current delays, counters and session clock."""
        ...

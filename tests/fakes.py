"""A deterministic, virtual-clock stand-in for the C++ search session.

Purpose:
    Let core tests run episodes, controllers and the label pipeline in
    milliseconds and with exact, repeatable numbers. Each iteration of size
    ``g`` costs ``1e-4 * g`` seconds and removes ``floor(0.01 * g * (delay -
    200 / g))`` delay when that is positive, so small groups stall higher.

Inputs:
    An initial delay and the number of trains; then segment requests.

Outputs:
    :class:`SegmentOutcome` and :class:`SessionStatus` values on a virtual
    clock that :func:`run_episode` reads through ``clock=fake.clock``.

Example:
    >>> fake = FakeSession(initial_delay=1000)
    >>> outcome = fake.run(SegmentRequest(Action(8), max_seconds=0.01))
    >>> outcome.delay_after < 1000
    True
"""

from __future__ import annotations

import copy
import math

from rail_recovery.core.domain import AnytimePoint
from rail_recovery.core.session import SegmentOutcome, SegmentRequest, SessionStatus

SECONDS_PER_TRAIN = 1e-4


class VirtualClock:
    """A clock that only moves when the fake session works."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class FakeSession:
    """Implements the ``SearchSession`` protocol with a closed-form model."""

    def __init__(
        self,
        initial_delay: int = 1000,
        num_trains: int = 10,
        clock: VirtualClock | None = None,
        setup_seconds: float = 0.0,
    ) -> None:
        self.clock = clock or VirtualClock()
        self.clock.now += setup_seconds
        self.initial_delay = initial_delay
        self.delay = initial_delay
        self.num_trains = num_trains
        self.iterations = 0
        self._started = self.clock.now

    def _iterate(self, group_size: int) -> bool:
        self.clock.now += SECONDS_PER_TRAIN * group_size
        self.iterations += 1
        drop = math.floor(0.01 * group_size * (self.delay - 200 / group_size))
        if drop <= 0:
            return False
        self.delay -= drop
        return True

    def run(self, request: SegmentRequest) -> SegmentOutcome:
        if request.max_seconds is None and request.max_iterations is None:
            raise ValueError("The fake needs a time or iteration limit")
        start, before, done, accepted = self.clock.now, self.delay, 0, 0
        improvements: list[AnytimePoint] = []
        limit = math.inf if request.max_seconds is None else request.max_seconds
        while self.clock.now - start < limit and (
            request.max_iterations is None or done < request.max_iterations
        ):
            done += 1
            if self._iterate(request.action.group_size):
                accepted += 1
                elapsed = self.clock.now - self._started
                improvements.append(AnytimePoint(elapsed, self.iterations, self.delay))
        return SegmentOutcome(
            iterations=done,
            accepted=accepted,
            failed=0,
            delay_before=before,
            delay_after=self.delay,
            seconds=self.clock.now - start,
            improvements=tuple(improvements),
        )

    def clone(self) -> FakeSession:
        twin = copy.copy(self)
        twin.clock = copy.copy(self.clock)
        return twin

    def reseed(self, seed: int) -> None:
        """The fake is deterministic, so seeds change nothing."""

    def status(self) -> SessionStatus:
        share, rest = divmod(self.delay, self.num_trains)
        delays = tuple(share + (1 if i < rest else 0) for i in range(self.num_trains))
        return SessionStatus(
            total_delay=self.delay,
            initial_delay=self.initial_delay,
            train_delays=delays,
            num_active=self.num_trains,
            elapsed_seconds=self.clock.now - self._started,
            iterations=self.iterations,
        )

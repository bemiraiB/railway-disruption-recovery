"""What a controller sees at a decision point, and how it is tracked over epochs.

Purpose:
    Bundle the budget position, the session status and the history of the
    last segment into an :class:`Observation`, and keep that history up to
    date between epochs with :class:`ObservationTracker`.

Inputs:
    The episode's budget and number of epochs, then after each segment the
    action that ran, its :class:`SegmentOutcome` and the new status.

Outputs:
    Frozen :class:`Observation` values for controllers and feature extraction.

Example:
    >>> tracker = ObservationTracker(budget_seconds=1.0, epochs=8)
    >>> first = tracker.observe(epoch=0, seconds_left=0.99, status=status)
    >>> first.is_first_epoch
    True
"""

from __future__ import annotations

from dataclasses import dataclass

from rail_recovery.core.actions import Action
from rail_recovery.core.session import SegmentOutcome, SessionStatus


@dataclass(frozen=True)
class Observation:
    """The controller's view at the start of an epoch."""

    budget_seconds: float
    seconds_left: float
    epoch: int
    epochs: int
    status: SessionStatus
    last_action: Action | None = None
    last_outcome: SegmentOutcome | None = None
    epochs_since_improvement: int = 0

    @property
    def is_first_epoch(self) -> bool:
        """True before any segment has run."""
        return self.last_outcome is None

    @property
    def fraction_left(self) -> float:
        """Share of the budget still available, clipped to ``[0, 1]``."""
        if self.budget_seconds <= 0:
            return 0.0
        return min(1.0, max(0.0, self.seconds_left / self.budget_seconds))


class ObservationTracker:
    """Keeps the last action, outcome and stagnation count between epochs."""

    def __init__(self, budget_seconds: float, epochs: int) -> None:
        """Start tracking an episode with ``epochs`` decisions over ``budget_seconds``."""
        self.budget_seconds = budget_seconds
        self.epochs = epochs
        self._last_action: Action | None = None
        self._last_outcome: SegmentOutcome | None = None
        self._since_improvement = 0

    def record(self, action: Action, outcome: SegmentOutcome) -> None:
        """Remember the segment that just ran."""
        self._last_action = action
        self._last_outcome = outcome
        self._since_improvement = 0 if outcome.improved else self._since_improvement + 1

    def observe(self, epoch: int, seconds_left: float, status: SessionStatus) -> Observation:
        """Observation for the start of ``epoch``."""
        return Observation(
            budget_seconds=self.budget_seconds,
            seconds_left=seconds_left,
            epoch=epoch,
            epochs=self.epochs,
            status=status,
            last_action=self._last_action,
            last_outcome=self._last_outcome,
            epochs_since_improvement=self._since_improvement,
        )

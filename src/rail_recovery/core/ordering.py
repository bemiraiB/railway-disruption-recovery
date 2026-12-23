"""Settings of the train-order search that follows the priced repair.

Purpose:
    Carry and validate the choices of the C++ order search, which changes who
    goes first in a cell, with every further order this forces. Times and
    delays are in simulator steps.

Inputs:
    Keyword arguments.

Outputs:
    Frozen settings objects; invalid values raise ``ValueError``.

Example:
    >>> OrderingSettings().group
    3
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OrderingSettings:
    """Choices of one order search; it uses all the time that pricing leaves."""

    #: Share of the whole time budget that is kept for the order search.
    time_share: float = 0.2
    hot: float = 2.0
    cold: float = 0.2
    order_share: float = 0.05
    reroute_share: float = 0.6
    group: int = 3
    push: int = 100
    kick_share: float = 0.0
    kick_moves: int = 100
    kick_cost: int = 2000
    delay_cap: int = 50
    margin: int = 100
    #: Compare with a full recalculation after every kept move. Slow; for tests.
    self_check: bool = False

    def __post_init__(self) -> None:
        if not 0 < self.time_share <= 1:
            raise ValueError("time_share must be in (0, 1]")
        if not 0 < self.cold <= self.hot:
            raise ValueError("temperatures must be positive and cold not above hot")
        if min(self.order_share, self.reroute_share, self.kick_share) < 0:
            raise ValueError("shares must be non-negative")
        if self.order_share + self.reroute_share > 1 or self.kick_share > 1:
            raise ValueError("shares must not add up to more than 1")
        if min(self.group, self.delay_cap) < 1:
            raise ValueError("group and delay_cap must be at least 1")
        if min(self.push, self.kick_moves, self.kick_cost, self.margin) < 0:
            raise ValueError("push, kick_moves, kick_cost and margin must be non-negative")

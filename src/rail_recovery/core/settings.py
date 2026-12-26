"""Limits and choices for one run of the one-shot solver.

Purpose:
    Validate and carry the settings of a single :func:`solve` call: group
    size, time and iteration limits, neighbourhood rule, replanning order,
    search mode (MAPF-LNS rules by default) and seed.

Inputs:
    Keyword arguments; at least one of a time budget or an iteration limit.

Outputs:
    A frozen :class:`SearchSettings`; invalid combinations raise ``ValueError``.

Example:
    >>> SearchSettings(group_size=8, time_budget_seconds=5.0).group_size
    8
"""

from __future__ import annotations

from dataclasses import dataclass

from rail_recovery.core.domain import Neighbourhood, ReplanOrder, SearchMode


@dataclass(frozen=True)
class SearchSettings:
    """Limits and choices for one solver run."""

    group_size: int
    time_budget_seconds: float | None = None
    max_iterations: int | None = None
    neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE
    replan_order: ReplanOrder = ReplanOrder.RANDOM
    seed: int = 0
    stop_at_zero_delay: bool = True
    mode: SearchMode = SearchMode.ORIGINAL
    #: Time limit of one iteration's replanning; ``None`` means a hundredth of the
    #: budget in ``ORIGINAL`` mode (as in MAPF-LNS) and no limit in ``LEGACY`` mode.
    replan_seconds: float | None = None

    def __post_init__(self) -> None:
        if self.group_size < 1:
            raise ValueError("group_size must be at least 1")
        if self.time_budget_seconds is not None and self.time_budget_seconds <= 0:
            raise ValueError("time_budget_seconds must be positive or None")
        if self.max_iterations is not None and self.max_iterations < 0:
            raise ValueError("max_iterations must be non-negative or None")
        if self.replan_seconds is not None and self.replan_seconds <= 0:
            raise ValueError("replan_seconds must be positive or None")
        if self.time_budget_seconds is None and self.max_iterations is None:
            raise ValueError("Set a time budget, an iteration limit or both")

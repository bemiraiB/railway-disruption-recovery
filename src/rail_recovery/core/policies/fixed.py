"""Fixed repair-group size and replanning order baseline.

The fixed policy uses the same group size, neighbourhood rule and replanning
order in every LNS iteration, whatever the remaining time budget. Because it
ignores the budget, one run with the largest budget also gives the result for
every smaller budget: the incumbent at time ``b`` is exactly what a run stopped
at ``b`` would return. (In ``ORIGINAL`` mode the per-iteration time limit is a
hundredth of the budget, so this holds as long as no single iteration hits that
limit, which is the normal case on our scenarios.)

Purpose:
    Describe the fixed-policy baseline for one-shot solver runs: one group size,
    neighbourhood rule and order for the whole run.

Inputs:
    A group size, neighbourhood rule and replanning order; a budget and seed per run.

Outputs:
    A frozen :class:`FixedPolicy` and the :class:`SearchSettings` for one solver run.

Example:
    >>> policy = FixedPolicy(group_size=16)
    >>> policy.search_settings(time_budget_seconds=5.0, seed=0).group_size
    16
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from rail_recovery.core.domain import Neighbourhood, ReplanOrder, SearchMode
from rail_recovery.core.settings import SearchSettings


@dataclass(frozen=True)
class FixedPolicy:
    """MAPF-LNS with a constant group size and replanning order."""

    group_size: int
    neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE
    replan_order: ReplanOrder = ReplanOrder.RANDOM
    mode: SearchMode = SearchMode.ORIGINAL

    #: The policy's choices do not depend on the time budget.
    budget_aware: ClassVar[bool] = False

    def __post_init__(self) -> None:
        if self.group_size < 1:
            raise ValueError("group_size must be at least 1")

    @property
    def name(self) -> str:
        """Short identifier used in result tables."""
        return f"fixed-{self.neighbourhood.value}-{self.replan_order.value}-g{self.group_size}"

    def search_settings(self, time_budget_seconds: float, seed: int) -> SearchSettings:
        """Solver settings for one run with the given budget and seed."""
        return SearchSettings(
            group_size=self.group_size,
            time_budget_seconds=time_budget_seconds,
            neighbourhood=self.neighbourhood,
            replan_order=self.replan_order,
            seed=seed,
            mode=self.mode,
        )

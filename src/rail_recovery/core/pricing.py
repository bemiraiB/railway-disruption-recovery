"""Settings of the priced repair: adaptive resource pricing, then LNS.

Purpose:
    Carry and validate the choices of :func:`solve_priced`. Adaptive Resource
    Pricing (MAPF-ARP, Wang et al., arXiv 2612.01756) lets trains clash at
    first, puts a rising price on every clash and replans only the trains
    involved. :meth:`PricingSettings.paper` is the published method;
    :meth:`PricingSettings.trains` adds our railway parts, each of which can be
    switched off on its own.

Inputs:
    Keyword arguments; the defaults are the values of the paper's Table 1.

Outputs:
    Frozen settings objects; invalid values raise ``ValueError``.

Example:
    >>> PricingSettings.trains().section_prices
    True
    >>> PricedRepairSettings(time_budget_seconds=10.0).group_size
    8
"""

from __future__ import annotations

import enum
import math
from dataclasses import dataclass, field

from rail_recovery.core.domain import Neighbourhood
from rail_recovery.core.ordering import OrderingSettings


class PricingStart(enum.Enum):
    """How the first, possibly clashing, plan is made."""

    SCRATCH = "scratch"  # the paper: every train from its start, one after the other
    TIMETABLE = "timetable"  # ours: the running timetable, late trains shifted


class PricedSearch(enum.Enum):
    """How the cheapest route is searched; both find the same lowest cost."""

    TIME_STEP = "time_step"  # the paper's space-time A*
    INTERVAL = "interval"  # ours: one node per price-free waiting interval


class StagnationRule(enum.Enum):
    """When the pricing loop counts as stuck."""

    REFERENCE_PROGRAM = "reference_program"  # as in the authors' program
    PAPER = "paper"  # as in the paper's text


@dataclass(frozen=True)
class PricingSettings:
    """One or more pricing runs, tried in the order of ``starts`` while time is left."""

    starts: tuple[PricingStart, ...] = (PricingStart.SCRATCH,)
    search: PricedSearch = PricedSearch.TIME_STEP
    stagnation_rule: StagnationRule = StagnationRule.REFERENCE_PROGRAM
    base_price: float = 1.0
    price_increment: float = 1.0
    stagnation_rounds: int = 30
    perturbation_scale: float = 1.4
    replan_share: float = 0.3
    hard_target_threshold: float = 10.0
    beam_width: int = 50
    #: Limit on pricing rounds per start; ``None`` means no limit.
    max_rounds: int | None = None
    #: Ours: also price head-on meetings in whole single-track sections.
    section_prices: bool = False
    section_base_price: float = 1.0
    hard_section_threshold: float = 10.0
    #: Ours: share of a run's time kept for repairing the clashes that are left. 0: off.
    repair_share: float = 0.0

    def __post_init__(self) -> None:
        if not self.starts:
            raise ValueError("starts must name at least one way to start")
        if self.base_price <= 0 or self.price_increment <= 0 or self.section_base_price <= 0:
            raise ValueError("prices must be positive")
        if self.perturbation_scale < 1:
            raise ValueError("perturbation_scale must be at least 1")
        if not 0 < self.replan_share <= 1:
            raise ValueError("replan_share must be in (0, 1]")
        if not 0 <= self.repair_share < 1:
            raise ValueError("repair_share must be in [0, 1)")
        if self.max_rounds is not None and self.max_rounds < 0:
            raise ValueError("max_rounds must be non-negative or None")

    @classmethod
    def paper(cls) -> PricingSettings:
        """The published method, with none of our additions."""
        return cls()

    @classmethod
    def trains(cls) -> PricingSettings:
        """The published method plus our railway additions."""
        return cls(
            starts=(PricingStart.TIMETABLE, PricingStart.SCRATCH),
            search=PricedSearch.INTERVAL,
            section_prices=True,
            repair_share=0.1,
        )


@dataclass(frozen=True)
class PricedRepairSettings:
    """Limits and choices of one priced repair; LNS or the order search uses the time left."""

    time_budget_seconds: float
    pricing: PricingSettings = field(default_factory=PricingSettings.trains)
    group_size: int = 8
    neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE
    #: LNS: the fast interval search instead of A* over time steps (same earliest arrivals).
    fast_lns: bool = False
    seed: int = 0
    #: ``None``: no train-order search. With it, the order search takes the place of LNS.
    ordering: OrderingSettings | None = None

    def __post_init__(self) -> None:
        if not 0 < self.time_budget_seconds < math.inf:
            raise ValueError("time_budget_seconds must be positive and finite")
        if self.group_size < 1:
            raise ValueError("group_size must be at least 1")


@dataclass(frozen=True)
class PricingRun:
    """What one pricing run did."""

    start: PricingStart
    feasible: bool
    repaired: bool
    adopted: bool
    rounds: int
    searches: int
    perturbations: int
    overloads_at_start: int
    overloads_at_end: int
    delay_before: int
    delay_after: int
    seconds: float

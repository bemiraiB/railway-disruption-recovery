"""Settings of the recovery after a breakdown: a first plan, then LNS.

Purpose:
    Carry and validate the choices of :func:`solve_recovery`. The method makes a
    better first plan than the safe one within its share of the time; LNS
    improves the best plan in the time that is left.

Inputs:
    Keyword arguments.

Outputs:
    Frozen settings and report objects; invalid values raise ``ValueError``.

Example:
    >>> RecoverySettings(time_budget_seconds=10.0).method
    <RecoveryMethod.SAFE_MIX: 'safe_mix'>
"""

from __future__ import annotations

import enum
import math
from dataclasses import dataclass, field

from rail_recovery.core.domain import Neighbourhood
from rail_recovery.core.ordering import OrderingSettings
from rail_recovery.core.pricing import PricingSettings


class RecoveryMethod(enum.Enum):
    """How the plan that LNS starts from is made."""

    SAFE_PLAN = "safe_plan"  # nothing: LNS starts from the delay-propagation plan
    SAFE_MIX = "safe_mix"  # ours: new routes where they fit, safe paths where nothing does
    PRICED_SAFE_MIX = "priced_safe_mix"  # ours, optional layer: prices, mixed at intervals
    COLLISION_SEARCH = "collision_search"  # rival: MAPF-LNS2 rebuilt for trains
    PARTIAL_REPLAN = "partial_replan"  # rival: Flatland 2020 winner's partial replanning
    PUSH = "push"  # rival: the recursive pushing of PUSH, adapted to trains


class PushBan(enum.Enum):
    """PUSH: what a train avoids after a push has failed."""

    STEP = "step"  # meeting the pushed train at that time step, as in the paper
    VISIT = "visit"  # meeting it on that cell during its whole stay
    TRAIN = "train"  # the pushed train altogether


@dataclass(frozen=True)
class HandoverSettings:
    """When LNS hands over to the train-order search."""

    #: Hand over once a window removed less than this share of the lateness that is left.
    least_gain: float = 0.005
    #: Length of one window, as a share of the budget.
    window_share: float = 0.05
    #: Share of the budget that the order search gets in any case.
    kept_share: float = 0.3
    #: Moves of the order search; its ``time_share`` is not used here.
    ordering: OrderingSettings = field(default_factory=OrderingSettings)

    def __post_init__(self) -> None:
        if not 0 <= self.least_gain < 1:
            raise ValueError("least_gain must be in [0, 1)")
        if not 0 < self.window_share <= 1:
            raise ValueError("window_share must be in (0, 1]")
        if not 0 < self.kept_share < 1:
            raise ValueError("kept_share must be in (0, 1)")


@dataclass(frozen=True)
class RecoverySettings:
    """Limits and choices of one recovery."""

    time_budget_seconds: float
    method: RecoveryMethod = RecoveryMethod.SAFE_MIX
    #: Share of the budget the method may use; it stops earlier when it is done.
    method_share: float = 1.0
    #: Safe-mix: most mixes with different random orders; the best one counts. They stop when
    #: only ``improve_share`` is left of the method's time.
    mixes: int = 1
    #: Safe-mix: how often a train may push others away before it takes its safe path.
    max_pushes: int = 0
    #: Safe-mix: before every mix but the first, remove clashes with the collision search
    #: until this many rounds in a row brought no progress; 0 mixes the late timetable itself.
    patience: int = 0
    #: Safe-mix: share of the budget for repeated safe-mix, which makes the plan better.
    improve_share: float = 0.0
    #: Repeated safe-mix: the price of one clash, in time steps, is drawn between these two.
    lowest_price: float = 3.0
    highest_price: float = 100.0
    #: Keep trains out of the cell of a broken-down train until its repair.
    walls: bool = True
    #: Priced safe-mix: share of the budget between two mixes.
    mix_every_share: float = 0.1
    pricing: PricingSettings = field(default_factory=PricingSettings.trains)
    #: Collision search: trains replanned per round.
    collision_group_size: int = 8
    #: PUSH: how often one train may be planned in one call (the paper's M).
    push_visits: int = 10
    push_ban: PushBan | str = PushBan.STEP
    #: PUSH: draw later trains more often; the paper draws all alike.
    push_draw_late: bool = True
    #: PUSH: give up a chain once the trains must arrive later in total.
    push_bounded: bool = True
    #: PUSH: first plan every late train once, by priority.
    push_first_pass: bool = True
    #: Safe-mix: spend ``improve_share`` on PUSH instead of repeated safe-mix.
    improve_with_push: bool = False
    #: LNS: trains replanned per iteration.
    group_size: int = 8
    neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE
    #: LNS: the fast interval search instead of A* over time steps (same earliest arrivals).
    fast_lns: bool = False
    #: Let the train-order search take over when LNS stalls; ``None``: LNS until the end.
    handover: HandoverSettings | None = None
    seed: int = 0

    def __post_init__(self) -> None:
        if not 0 < self.time_budget_seconds < math.inf:
            raise ValueError("time_budget_seconds must be positive and finite")
        if not 0 < self.method_share <= 1:
            raise ValueError("method_share must be in (0, 1]")
        if not 0 < self.mix_every_share <= 1:
            raise ValueError("mix_every_share must be in (0, 1]")
        if not 0 <= self.improve_share <= 1:
            raise ValueError("improve_share must be in [0, 1]")
        if not 0 < self.lowest_price <= self.highest_price:
            raise ValueError("prices must be positive, the lowest one first")
        object.__setattr__(self, "push_ban", PushBan(self.push_ban))
        if self.push_visits < 1:
            raise ValueError("push_visits must be at least 1")
        if self.mixes < 1:
            raise ValueError("mixes must be at least 1")
        if self.max_pushes < 0 or self.patience < 0:
            raise ValueError("max_pushes and patience must not be negative")
        if self.group_size < 1 or self.collision_group_size < 1:
            raise ValueError("group sizes must be at least 1")


@dataclass(frozen=True)
class RecoveryReport:
    """What the method did before LNS took over."""

    method: RecoveryMethod
    complete: bool = False
    adopted: bool = False
    mixes: int = 0
    safe_paths: int = 0
    pushes: int = 0
    searches: int = 0
    improve_rounds: int = 0
    improve_kept: int = 0
    rounds: int = 0
    clashes_at_start: int = 0
    clashes_at_end: int = 0
    delay_before: int = 0
    delay_after: int = 0
    #: Seconds until the method's first valid plan; ``None`` when it found none.
    first_plan_seconds: float | None = None
    seconds: float = 0.0
    #: Seconds until the train-order search took over; ``None`` without one.
    handed_over_at: float | None = None

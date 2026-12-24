"""Priced repair: adaptive resource pricing followed by LNS, on the C++ core.

Purpose:
    Repair a disrupted timetable within a time budget. The safe
    delay-propagation plan comes first. Then each pricing run may replace it by
    a better valid plan, and LNS improves the result in the time that is left.
    The session always holds a valid plan, so a pricing run that ends with
    clashes changes nothing.

Inputs:
    A :class:`RepairProblem` and :class:`PricedRepairSettings`.

Outputs:
    A :class:`RepairResult` and one :class:`PricingRun` per pricing run.

Example:
    >>> result, runs = solve_priced(problem, PricedRepairSettings(time_budget_seconds=10.0))
    >>> result.final_delay <= result.initial_delay
    True
"""

from __future__ import annotations

import logging
from dataclasses import fields

import rail_recovery._lns_core as _lns_core
from rail_recovery.adapters.lns.conversion import NEIGHBOURHOOD, build_rail_graph, to_core_agent
from rail_recovery.adapters.lns.session import DEFAULT_MAX_EXPANSIONS
from rail_recovery.core.domain import AnytimePoint, RepairProblem, RepairResult, TrainPath
from rail_recovery.core.ordering import OrderingSettings
from rail_recovery.core.pricing import (
    PricedRepairSettings,
    PricedSearch,
    PricingRun,
    PricingSettings,
    PricingStart,
    StagnationRule,
)

LOGGER = logging.getLogger(__name__)

START = {
    PricingStart.SCRATCH: _lns_core.PricingStart.SCRATCH,
    PricingStart.TIMETABLE: _lns_core.PricingStart.TIMETABLE,
}
SEARCH = {
    PricedSearch.TIME_STEP: _lns_core.SearchKind.TIME_STEP,
    PricedSearch.INTERVAL: _lns_core.SearchKind.INTERVAL,
}
STAGNATION = {
    StagnationRule.REFERENCE_PROGRAM: _lns_core.StagnationRule.REFERENCE_PROGRAM,
    StagnationRule.PAPER: _lns_core.StagnationRule.PAPER,
}

#: A second pricing run needs at least this share of the budget to be worth starting.
MIN_SHARE_FOR_NEXT_RUN = 0.4


def to_core_request(
    settings: PricingSettings, start: PricingStart, max_seconds: float
) -> _lns_core.PricingRequest:
    """Convert pricing settings to the C++ request of one run."""
    request = _lns_core.PricingRequest()
    request.start = START[start]
    request.search = SEARCH[settings.search]
    request.stagnation_rule = STAGNATION[settings.stagnation_rule]
    request.base_price = settings.base_price
    request.price_increment = settings.price_increment
    request.stagnation_rounds = settings.stagnation_rounds
    request.perturbation_scale = settings.perturbation_scale
    request.replan_share = settings.replan_share
    request.hard_target_threshold = settings.hard_target_threshold
    request.beam_width = settings.beam_width
    request.section_prices = settings.section_prices
    request.section_base_price = settings.section_base_price
    request.hard_section_threshold = settings.hard_section_threshold
    request.max_rounds = -1 if settings.max_rounds is None else settings.max_rounds
    request.max_seconds = max_seconds
    request.repair_seconds = settings.repair_share * max_seconds
    return request


def to_core_ordering(settings: OrderingSettings, max_seconds: float) -> _lns_core.OrderingRequest:
    """Convert order-search settings to the C++ request."""
    request = _lns_core.OrderingRequest()
    for item in fields(settings):
        if item.name != "time_share":
            setattr(request, item.name, getattr(settings, item.name))
    request.max_seconds = max_seconds
    return request


def _run_pricing(
    session: _lns_core.LnsSession, settings: PricingSettings, start: PricingStart, seconds: float
) -> PricingRun:
    raw = session.run_pricing(to_core_request(settings, start, seconds))
    return PricingRun(
        start=start,
        feasible=raw.feasible,
        repaired=raw.repaired,
        adopted=raw.adopted,
        rounds=raw.rounds,
        searches=raw.searches,
        perturbations=raw.perturbations,
        overloads_at_start=raw.overloads_at_start,
        overloads_at_end=raw.overloads_at_end,
        delay_before=raw.delay_before,
        delay_after=raw.delay_after,
        seconds=raw.seconds,
    )


def solve_priced(
    problem: RepairProblem, settings: PricedRepairSettings
) -> tuple[RepairResult, tuple[PricingRun, ...]]:
    """Repair ``problem`` with adaptive resource pricing, then LNS.

    Args:
        problem: The rail network and the trains; every active train needs a
            reference path.
        settings: Time budget, pricing parameters and the LNS setting.

    Returns:
        The best plan found, and what each pricing run did.
    """
    graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    agents = [to_core_agent(train) for train in problem.trains]
    session = _lns_core.LnsSession(
        graph, agents, problem.current_time, problem.horizon, settings.seed
    )
    session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, DEFAULT_MAX_EXPANSIONS)
    budget = settings.time_budget_seconds
    curve = [AnytimePoint(session.elapsed_seconds, 0, session.total_delay)]
    runs: list[PricingRun] = []
    kept = settings.ordering.time_share * budget if settings.ordering else 0.0
    for start in settings.pricing.starts:
        left = budget - kept - session.elapsed_seconds
        if session.total_delay == 0 or left < MIN_SHARE_FOR_NEXT_RUN * (budget - kept) or left <= 0:
            break
        runs.append(_run_pricing(session, settings.pricing, start, left))
        if runs[-1].adopted:
            curve.append(AnytimePoint(session.elapsed_seconds, 0, session.total_delay))

    left = budget - session.elapsed_seconds
    if settings.ordering and session.total_delay > 0 and left > 0:
        order = session.run_ordering(to_core_ordering(settings.ordering, left))
        LOGGER.debug("order search: %d moves, %d kept, %d dropped, %d kicks, delay %d -> %d",
                     order.moves, order.kept, order.dropped, order.kicks,
                     order.delay_before, order.delay_after)  # fmt: skip
        curve.append(AnytimePoint(session.elapsed_seconds, 0, session.total_delay))

    request = _lns_core.SegmentRequest()
    request.group_size = settings.group_size
    request.neighbourhood = NEIGHBOURHOOD[settings.neighbourhood]
    if settings.fast_lns:
        request.search = _lns_core.LnsSearch.INTERVAL
    request.max_seconds = max(0.0, budget - session.elapsed_seconds)
    request.replan_seconds = budget / 100  # as in MAPF-LNS
    lns = session.run(request)
    curve.extend(
        AnytimePoint(point.elapsed_seconds, point.iteration, point.total_delay)
        for point in lns.improvements
    )
    result = RepairResult(
        success=True,
        message="ok",
        curve=tuple(curve),
        iterations=lns.iterations,
        accepted_iterations=lns.accepted,
        failed_iterations=lns.failed,
        runtime_seconds=session.elapsed_seconds,
        initial_solution_seconds=session.initial_solution_seconds,
        initial_delay=session.initial_delay,
        final_delay=session.total_delay,
        paths=tuple(
            TrainPath(path.start_time, tuple(path.states)) if len(path) else None
            for path in session.paths
        ),
        free_flow_arrivals=tuple(None if value < 0 else value for value in session.free_flow),
    )
    return result, tuple(runs)

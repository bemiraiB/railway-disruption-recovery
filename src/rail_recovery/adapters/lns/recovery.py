"""Recovery after a breakdown on the C++ core: safe plan, better first plan, LNS.

Purpose:
    Repair a disrupted timetable within a time budget. The safe plan (delay
    propagation: same routes, same order) comes first and is never lost. The
    chosen method then tries to make a better first plan, and LNS improves the
    better of the two until the time is up, or until it stalls and the train-order
    search takes over (``handover``).

Inputs:
    A :class:`RepairProblem` whose active trains all have a reference path, and
    :class:`RecoverySettings`.

Outputs:
    A :class:`RepairResult` and a :class:`RecoveryReport`.

Example:
    >>> result, report = solve_recovery(problem, RecoverySettings(time_budget_seconds=10.0))
    >>> result.final_delay <= result.initial_delay
    True
"""

from __future__ import annotations

from dataclasses import replace

import rail_recovery._lns_core as _lns_core
from rail_recovery.adapters.lns.conversion import NEIGHBOURHOOD, build_rail_graph, to_core_agent
from rail_recovery.adapters.lns.handover import Stages, repair_then_order
from rail_recovery.adapters.lns.pricing import to_core_request
from rail_recovery.adapters.lns.session import DEFAULT_MAX_EXPANSIONS
from rail_recovery.core.domain import AnytimePoint, RepairProblem, RepairResult, TrainPath
from rail_recovery.core.pricing import PricingStart
from rail_recovery.core.recovery import (
    PushBan,
    RecoveryMethod,
    RecoveryReport,
    RecoverySettings,
)

METHOD = {
    RecoveryMethod.SAFE_MIX: _lns_core.RecoveryMethod.SAFE_MIX,
    RecoveryMethod.PRICED_SAFE_MIX: _lns_core.RecoveryMethod.PRICED_SAFE_MIX,
    RecoveryMethod.COLLISION_SEARCH: _lns_core.RecoveryMethod.COLLISION_SEARCH,
    RecoveryMethod.PARTIAL_REPLAN: _lns_core.RecoveryMethod.PARTIAL_REPLAN,
    RecoveryMethod.PUSH: _lns_core.RecoveryMethod.PUSH,
}


def _run_method(
    session: _lns_core.LnsSession, settings: RecoverySettings, seconds: float
) -> RecoveryReport:
    if settings.method is RecoveryMethod.SAFE_PLAN:
        delay = session.total_delay
        return RecoveryReport(settings.method, delay_before=delay, delay_after=delay)
    request = _lns_core.RecoveryRequest()
    request.method = METHOD[settings.method]
    request.max_seconds = seconds
    request.mixes = settings.mixes
    request.max_pushes = settings.max_pushes
    request.patience = settings.patience
    request.improve_seconds = settings.improve_share * settings.time_budget_seconds
    request.lowest_price = settings.lowest_price
    request.highest_price = settings.highest_price
    request.walls = settings.walls
    request.mix_every_seconds = settings.mix_every_share * settings.time_budget_seconds
    request.pricing = to_core_request(settings.pricing, PricingStart.TIMETABLE, seconds)
    request.group_size = settings.collision_group_size
    push = _lns_core.PushSettings()
    push.visits = settings.push_visits
    push.ban = getattr(_lns_core.PushBanKind, PushBan(settings.push_ban).name)
    push.draw_late = settings.push_draw_late
    push.bounded = settings.push_bounded
    push.first_pass = settings.push_first_pass
    push.call_seconds = settings.time_budget_seconds / 100  # as for one LNS replanning
    request.push = push
    request.improve_with_push = settings.improve_with_push
    raw = session.run_recovery(request)
    return RecoveryReport(
        method=settings.method,
        complete=raw.complete,
        adopted=raw.adopted,
        mixes=raw.mixes,
        safe_paths=raw.safe_paths,
        pushes=raw.pushes,
        searches=raw.searches,
        improve_rounds=raw.improve_rounds,
        improve_kept=raw.improve_kept,
        rounds=raw.rounds,
        clashes_at_start=raw.clashes_at_start,
        clashes_at_end=raw.clashes_at_end,
        delay_before=raw.delay_before,
        delay_after=raw.delay_after,
        first_plan_seconds=None if raw.first_plan_seconds < 0 else raw.first_plan_seconds,
        seconds=raw.seconds,
    )


def solve_recovery(
    problem: RepairProblem, settings: RecoverySettings
) -> tuple[RepairResult, RecoveryReport]:
    """Repair ``problem`` after a breakdown.

    Args:
        problem: The rail network and the trains; every active train needs a
            reference path.
        settings: Time budget, first-plan method and LNS choices.

    Returns:
        The best plan found, and what the first-plan method did.
    """
    graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    agents = [to_core_agent(train) for train in problem.trains]
    session = _lns_core.LnsSession(
        graph, agents, problem.current_time, problem.horizon, settings.seed
    )
    session.initialize(_lns_core.InitialSolution.DELAY_PROPAGATION, DEFAULT_MAX_EXPANSIONS)
    budget = settings.time_budget_seconds
    curve = [AnytimePoint(session.elapsed_seconds, 0, session.total_delay)]
    left = max(0.0, min(settings.method_share * budget, budget - session.elapsed_seconds))
    report = _run_method(session, settings, left)
    if report.adopted:
        curve.append(AnytimePoint(session.elapsed_seconds, 0, session.total_delay))

    request = _lns_core.SegmentRequest()
    request.group_size = settings.group_size
    request.neighbourhood = NEIGHBOURHOOD[settings.neighbourhood]
    if settings.fast_lns:
        request.search = _lns_core.LnsSearch.INTERVAL
    request.replan_seconds = budget / 100  # as in MAPF-LNS
    if settings.handover:
        timetable_delay = sum(
            train.reference_time - free
            for train, free in zip(problem.trains, session.free_flow, strict=True)
            if free >= 0 and train.reference_time > free
        )
        stages = repair_then_order(session, request, settings.handover, budget, timetable_delay)
        report = replace(report, handed_over_at=stages.handed_over_at)
    else:
        request.max_seconds = max(0.0, budget - session.elapsed_seconds)
        lns = session.run(request)
        points = tuple(
            AnytimePoint(point.elapsed_seconds, point.iteration, point.total_delay)
            for point in lns.improvements
        )
        stages = Stages(lns.iterations, lns.accepted, lns.failed, points, session.elapsed_seconds)
    curve.extend(stages.improvements)
    result = RepairResult(
        success=True,
        message="ok",
        curve=tuple(curve),
        iterations=stages.iterations,
        accepted_iterations=stages.accepted,
        failed_iterations=stages.failed,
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
    return result, report

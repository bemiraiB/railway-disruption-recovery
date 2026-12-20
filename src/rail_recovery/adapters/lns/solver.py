"""One-shot MAPF-LNS repair with a fixed action (the original solver interface).

Purpose:
    Build an initial plan for a replanning problem and improve it with one
    fixed group size, neighbourhood rule and replanning order until a time or
    iteration limit. Used by the scenario generator and the fixed-policy sweep.

Inputs:
    A :class:`RepairProblem`, :class:`SearchSettings` and an
    :class:`InitialSolution` choice.

Outputs:
    A :class:`RepairResult` with the best plan and its anytime curve.

Example:
    >>> settings = SearchSettings(group_size=8, time_budget_seconds=1.0)
    >>> result = solve(problem, settings)
    >>> result.final_delay <= result.initial_delay
    True
"""

from __future__ import annotations

import rail_recovery._lns_core as _lns_core
from rail_recovery.adapters.lns.conversion import (
    INITIAL,
    build_rail_graph,
    from_core_result,
    to_core_agent,
    to_core_settings,
)
from rail_recovery.core.domain import InitialSolution, RepairProblem, RepairResult
from rail_recovery.core.settings import SearchSettings


def solve(
    problem: RepairProblem,
    settings: SearchSettings,
    initial: InitialSolution = InitialSolution.DELAY_PROPAGATION,
) -> RepairResult:
    """Build an initial plan for ``problem`` and improve it with MAPF-LNS.

    Args:
        problem: The rail network and the trains to plan.
        settings: Group size, replanning order, limits and seed.
        initial: How to build the first feasible plan. Delay propagation needs a
            reference path for every active train.

    Returns:
        The best plan found, with its anytime curve.
    """
    graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    agents = [to_core_agent(train) for train in problem.trains]
    solver = _lns_core.RepairSolver(graph, agents, problem.current_time, problem.horizon)
    raw = solver.solve(INITIAL[initial], to_core_settings(settings))
    return from_core_result(raw)

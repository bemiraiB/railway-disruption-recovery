"""Conversion between the Python domain types and the compiled C++ core.

Purpose:
    Map enums, train snapshots, settings and results between
    :mod:`rail_recovery.core` and :mod:`rail_recovery._lns_core`, and build the
    C++ rail graph from Flatland transition masks.

Inputs:
    Domain objects (:class:`TrainSnapshot`, :class:`SearchSettings`, ...) or raw
    ``_lns_core`` results.

Outputs:
    ``_lns_core`` objects ready for the solver, or domain objects built from a
    solver result.

Example:
    >>> graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    >>> agents = [to_core_agent(train) for train in problem.trains]
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from numpy.typing import NDArray

import rail_recovery._lns_core as _lns_core
from rail_recovery.core.domain import (
    AnytimePoint,
    InitialSolution,
    Neighbourhood,
    RepairResult,
    ReplanOrder,
    SearchMode,
    TrainPath,
    TrainSnapshot,
    TrainStatus,
)
from rail_recovery.core.settings import SearchSettings

STATUS = {
    TrainStatus.OFF_MAP: _lns_core.AgentStatus.OFF_MAP,
    TrainStatus.ON_MAP: _lns_core.AgentStatus.ON_MAP,
    TrainStatus.DONE: _lns_core.AgentStatus.DONE,
}
INITIAL = {
    InitialSolution.PRIORITIZED_PLANNING: _lns_core.InitialSolution.PRIORITIZED_PLANNING,
    InitialSolution.DELAY_PROPAGATION: _lns_core.InitialSolution.DELAY_PROPAGATION,
    InitialSolution.PUSH_AND_SWAP: _lns_core.InitialSolution.PUSH_AND_SWAP,
}
NEIGHBOURHOOD = {
    Neighbourhood.RANDOM: _lns_core.NeighbourhoodStrategy.RANDOM,
    Neighbourhood.DELAY_BASED: _lns_core.NeighbourhoodStrategy.DELAY_BASED,
    Neighbourhood.AGENT_BASED: _lns_core.NeighbourhoodStrategy.AGENT_BASED,
    Neighbourhood.MAP_BASED: _lns_core.NeighbourhoodStrategy.MAP_BASED,
    Neighbourhood.ADAPTIVE: _lns_core.NeighbourhoodStrategy.ADAPTIVE,
    Neighbourhood.DELAY_WALK: _lns_core.NeighbourhoodStrategy.DELAY_WALK,
}
MODE = {
    SearchMode.ORIGINAL: _lns_core.SearchMode.ORIGINAL,
    SearchMode.LEGACY: _lns_core.SearchMode.LEGACY,
}
ORDER = {
    ReplanOrder.RANDOM: _lns_core.ReplanOrder.RANDOM,
    ReplanOrder.MOST_DELAYED_FIRST: _lns_core.ReplanOrder.MOST_DELAYED_FIRST,
    ReplanOrder.SHORTEST_ROUTE_FIRST: _lns_core.ReplanOrder.SHORTEST_ROUTE_FIRST,
    ReplanOrder.AGENT_ID: _lns_core.ReplanOrder.AGENT_ID,
    ReplanOrder.LONGEST_ROUTE_FIRST: _lns_core.ReplanOrder.LONGEST_ROUTE_FIRST,
}


def to_core_path(path: TrainPath) -> _lns_core.Path:
    """Convert a domain path to the C++ path type."""
    return _lns_core.Path(path.start_time, list(path.states))


def to_core_agent(train: TrainSnapshot) -> _lns_core.AgentSpec:
    """Convert a train snapshot to the C++ agent specification."""
    spec = _lns_core.AgentSpec()
    spec.id = train.handle
    spec.status = STATUS[train.status]
    spec.current_state = train.current_state
    spec.entry_state = train.entry_state
    spec.target_cell = train.target_cell
    spec.earliest_move_time = train.earliest_move_time
    if train.reference_path is not None:
        spec.reference_path = to_core_path(train.reference_path)
    spec.reference_time = train.reference_time
    return spec


def to_core_settings(settings: SearchSettings) -> _lns_core.LnsSettings:
    """Convert one-shot solver settings to the C++ settings type."""
    core = _lns_core.LnsSettings()
    core.group_size = settings.group_size
    core.time_budget_seconds = settings.time_budget_seconds or 0.0
    core.max_iterations = -1 if settings.max_iterations is None else settings.max_iterations
    core.neighbourhood = NEIGHBOURHOOD[settings.neighbourhood]
    core.replan_order = ORDER[settings.replan_order]
    core.seed = settings.seed
    core.stop_at_zero_delay = settings.stop_at_zero_delay
    core.mode = MODE[settings.mode]
    core.replan_seconds = -1.0 if settings.replan_seconds is None else settings.replan_seconds
    return core


def build_rail_graph(height: int, width: int, transitions: NDArray[Any]) -> _lns_core.RailGraph:
    """Build the C++ rail graph from ``height * width * 4`` transition bitmasks."""
    masks = np.ascontiguousarray(transitions, dtype=np.uint8).reshape(-1)
    return _lns_core.RailGraph(height, width, masks)


def from_core_result(raw: _lns_core.SolveResult) -> RepairResult:
    """Convert a C++ solve result to the domain result type."""
    paths: list[TrainPath | None] = [
        TrainPath(path.start_time, tuple(path.states)) if len(path) else None for path in raw.paths
    ]
    free_flow: Sequence[int] = raw.free_flow_arrivals
    return RepairResult(
        success=raw.success,
        message=raw.message,
        curve=tuple(
            AnytimePoint(point.elapsed_seconds, point.iteration, point.total_delay)
            for point in raw.curve
        ),
        iterations=raw.iterations,
        accepted_iterations=raw.accepted_iterations,
        failed_iterations=raw.failed_iterations,
        runtime_seconds=raw.runtime_seconds,
        initial_solution_seconds=raw.initial_solution_seconds,
        initial_delay=raw.initial_delay,
        final_delay=raw.final_delay,
        paths=tuple(paths),
        free_flow_arrivals=tuple(None if value < 0 else value for value in free_flow),
    )

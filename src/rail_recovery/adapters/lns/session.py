"""The C++ step-wise search session behind the core's ``SearchSession`` port.

Purpose:
    Build a :class:`_lns_core.LnsSession` for a replanning problem, build its
    safe first plan, and translate requests, outcomes and status between the
    core's plain Python types and the C++ module. The neighbourhood rule and
    search mode are fixed per session; by default the MAPF-LNS rules
    (``adaptive`` neighbourhood, ``original`` mode). The controller studies so
    far used ``delay_based`` with ``legacy`` mode (design: Action space).
    ``replan_seconds`` is the per-iteration limit of ``original`` mode; MAPF-LNS
    uses one hundredth of the run's budget. Left as ``None`` there is no limit,
    because a step-wise session does not know the run's budget.

Inputs:
    A :class:`RepairProblem`, an initial-plan rule, a seed, an expansion
    limit, a neighbourhood rule and a search mode; then :class:`SegmentRequest`
    values.

Outputs:
    :class:`SegmentOutcome` and :class:`SessionStatus` values; raises
    ``RuntimeError`` when no first plan can be built.

Example:
    >>> session = CppLnsSession.create(scenario.problem, seed=0)
    >>> outcome = session.run(SegmentRequest(Action(8), max_seconds=0.1))
    >>> session.status().total_delay == outcome.delay_after
    True
"""

from __future__ import annotations

import math

import rail_recovery._lns_core as _lns_core
from rail_recovery.adapters.lns.conversion import (
    INITIAL,
    MODE,
    NEIGHBOURHOOD,
    ORDER,
    build_rail_graph,
    to_core_agent,
)
from rail_recovery.core.domain import (
    AnytimePoint,
    InitialSolution,
    Neighbourhood,
    RepairProblem,
    SearchMode,
)
from rail_recovery.core.session import SegmentOutcome, SegmentRequest, SessionStatus

#: Per-search A* expansion limit, as in the one-shot solver.
DEFAULT_MAX_EXPANSIONS = 2_000_000


class CppLnsSession:
    """A :class:`~rail_recovery.core.session.SearchSession` backed by the C++ core."""

    def __init__(
        self,
        core: _lns_core.LnsSession,
        neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE,
        mode: SearchMode = SearchMode.ORIGINAL,
        replan_seconds: float | None = None,
    ) -> None:
        """Wrap an initialised C++ session; use :meth:`create` to build one."""
        if not core.initialized:
            raise ValueError("The C++ session must be initialised first")
        if replan_seconds is not None and replan_seconds <= 0:
            raise ValueError("replan_seconds must be > 0")
        self._core = core
        self._neighbourhood = neighbourhood
        self._mode = mode
        self._replan_seconds = replan_seconds

    @classmethod
    def create(
        cls,
        problem: RepairProblem,
        initial: InitialSolution = InitialSolution.DELAY_PROPAGATION,
        seed: int = 0,
        max_expansions: int = DEFAULT_MAX_EXPANSIONS,
        neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE,
        mode: SearchMode = SearchMode.ORIGINAL,
        replan_seconds: float | None = None,
    ) -> CppLnsSession:
        """Build the session and its safe first plan (this starts the session clock)."""
        graph = build_rail_graph(problem.height, problem.width, problem.transitions)
        agents = [to_core_agent(train) for train in problem.trains]
        core = _lns_core.LnsSession(graph, agents, problem.current_time, problem.horizon, seed)
        core.initialize(INITIAL[initial], max_expansions, MODE[mode])
        return cls(core, neighbourhood, mode, replan_seconds)

    def run(self, request: SegmentRequest) -> SegmentOutcome:
        """Run LNS iterations with the request's action until a limit is reached."""
        raw = _lns_core.SegmentRequest()
        raw.group_size = request.action.group_size
        raw.neighbourhood = NEIGHBOURHOOD[self._neighbourhood]
        raw.mode = MODE[self._mode]
        raw.order = ORDER[request.action.order]
        raw.max_seconds = math.inf if request.max_seconds is None else request.max_seconds
        raw.max_iterations = -1 if request.max_iterations is None else request.max_iterations
        raw.stop_at_zero_delay = True
        if self._replan_seconds is not None:
            raw.replan_seconds = self._replan_seconds
        result = self._core.run(raw)
        return SegmentOutcome(
            iterations=result.iterations,
            accepted=result.accepted,
            failed=result.failed,
            delay_before=result.delay_before,
            delay_after=result.delay_after,
            seconds=result.seconds,
            improvements=tuple(
                AnytimePoint(p.elapsed_seconds, p.iteration, p.total_delay)
                for p in result.improvements
            ),
        )

    def clone(self) -> CppLnsSession:
        """Independent copy that continues from the same plan, counters and generator."""
        return CppLnsSession(
            self._core.clone(), self._neighbourhood, self._mode, self._replan_seconds
        )

    def reseed(self, seed: int) -> None:
        """Replace the random generator."""
        self._core.reseed(seed)

    def status(self) -> SessionStatus:
        """Current delays, counters and session clock."""
        core = self._core
        return SessionStatus(
            total_delay=core.total_delay,
            initial_delay=core.initial_delay,
            train_delays=tuple(core.train_delays),
            num_active=core.num_active,
            elapsed_seconds=core.elapsed_seconds,
            iterations=core.iterations,
        )

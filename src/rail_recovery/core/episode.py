"""Run one controlled episode: a budget split into decision epochs.

Purpose:
    The single place where the budget clock, decision epochs and scoring
    rules live (design: Clock and decision points; ADR-0004). Every method,
    from a fixed setting to the learned controller, is run through
    :func:`run_episode`, so they are timed and scored the same way.

Inputs:
    A factory that builds the search session (its safe first plan counts
    against the budget), a :class:`Controller`, an :class:`EpisodeConfig`
    and optionally a clock (tests pass a virtual one).

Outputs:
    An :class:`EpisodeResult`: delay of the incumbent at time <= budget, the
    anytime curve on the episode clock, every decision and the time spent
    inside the controller.

Example:
    >>> result = run_episode(lambda: CppLnsSession.create(problem), FixedController(Action(8)),
    ...                      EpisodeConfig(budget_seconds=1.0))
    >>> result.final_delay <= result.initial_delay
    True
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from rail_recovery.core.domain import AnytimePoint
from rail_recovery.core.metrics import delay_at_budget
from rail_recovery.core.observation import ObservationTracker
from rail_recovery.core.policies.base import Controller, EpisodeContext
from rail_recovery.core.session import SearchSession, SegmentRequest


@dataclass(frozen=True)
class EpisodeConfig:
    """Budget in seconds and default number of decision epochs."""

    budget_seconds: float
    epochs: int = 8
    seed: int = 0

    def __post_init__(self) -> None:
        if self.budget_seconds <= 0:
            raise ValueError("budget_seconds must be positive")
        if self.epochs < 1:
            raise ValueError("epochs must be at least 1")


@dataclass(frozen=True)
class DecisionRecord:
    """One epoch's decision; ``ran`` is False when no time was left for it."""

    epoch: int
    action: str
    fallback: str | None
    ran: bool


@dataclass(frozen=True)
class EpisodeResult:
    """Outcome of one episode, scored at the budget."""

    controller: str
    budget_seconds: float
    initial_delay: int
    final_delay: float
    curve: tuple[AnytimePoint, ...]
    decisions: tuple[DecisionRecord, ...]
    controller_seconds: float

    @property
    def fallbacks(self) -> int:
        """Number of decisions that used a fallback action."""
        return sum(record.fallback is not None for record in self.decisions)


def run_episode(
    make_session: Callable[[], SearchSession],
    controller: Controller,
    config: EpisodeConfig,
    clock: Callable[[], float] = time.perf_counter,
) -> EpisodeResult:
    """Run ``controller`` on a fresh session for ``config.budget_seconds``."""
    budget = config.budget_seconds
    t0 = clock()
    session = make_session()
    epochs = controller.epochs or config.epochs
    controller.reset(EpisodeContext(budget_seconds=budget, epochs=epochs, seed=config.seed))
    tracker = ObservationTracker(budget, epochs)
    start = session.status()
    curve = [AnytimePoint(clock() - t0, start.iterations, start.total_delay)]
    decisions: list[DecisionRecord] = []
    controller_seconds = 0.0

    for epoch in range(epochs):
        deadline = t0 + (epoch + 1) * budget / epochs
        observation = tracker.observe(epoch, t0 + budget - clock(), session.status())
        before = clock()
        decision = controller.act(observation)
        controller_seconds += clock() - before
        remaining = deadline - clock()
        ran = remaining > 0
        decisions.append(DecisionRecord(epoch, decision.action.name, decision.fallback, ran))
        if not ran:
            continue
        wall_start = clock() - t0
        session_start = session.status().elapsed_seconds
        outcome = session.run(SegmentRequest(decision.action, max_seconds=remaining))
        curve.extend(
            AnytimePoint(
                wall_start + point.elapsed_seconds - session_start,
                point.iteration,
                point.total_delay,
            )
            for point in outcome.improvements
        )
        tracker.record(decision.action, outcome)
        feedback = tracker.observe(epoch + 1, t0 + budget - clock(), session.status())
        before = clock()
        controller.observe(feedback)
        controller_seconds += clock() - before

    return EpisodeResult(
        controller=controller.name,
        budget_seconds=budget,
        initial_delay=start.total_delay,
        final_delay=delay_at_budget(curve, budget),
        curve=tuple(curve),
        decisions=tuple(decisions),
        controller_seconds=controller_seconds,
    )

"""Rollout costs: how good is each action from a given search state?

Purpose:
    The teacher at the heart of the imitation method (ADR-0005). From a
    paused search session it estimates, for every action, the delay that
    would be left at the deadline if that action ran for one epoch and the
    base policy ran for the rest. Each estimate averages several
    continuation seeds; all actions share the same seeds (common random
    numbers), which makes their differences far less noisy.

Inputs:
    A session to clone, the candidate actions, the base action, the epoch
    length and the seconds left until the deadline, and continuation seeds.

Outputs:
    A :class:`RolloutCosts` with the mean and standard error per action and
    the teacher's choice.

Example:
    >>> costs = rollout_costs(session, space, base=Action(16), epoch_seconds=0.125,
    ...                       seconds_left=0.875, seeds=(11, 12, 13))
    >>> costs.teacher_action in space
    True
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.session import SearchSession, SegmentRequest

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class RolloutCosts:
    """Mean final delay and its standard error for each action."""

    actions: tuple[Action, ...]
    mean: FloatArray
    sem: FloatArray
    base: Action

    @property
    def teacher_action(self) -> Action:
        """Lowest mean cost; the base action wins ties within one standard error."""
        best = int(np.argmin(self.mean))
        base = self.actions.index(self.base)
        if self.mean[base] <= self.mean[best] + self.sem[best]:
            return self.base
        return self.actions[best]

    def regret(self) -> FloatArray:
        """``(c(a) - min c) / c(base)``: loss relative to the base policy's outcome."""
        base_cost = self.mean[self.actions.index(self.base)]
        regret = (self.mean - self.mean.min()) / max(float(base_cost), 1.0)
        return np.asarray(regret, dtype=np.float64)


def continue_with(
    session: SearchSession, first: Action, base: Action, first_seconds: float, rest_seconds: float
) -> int:
    """Run ``first`` then ``base`` on ``session``; return the delay left at the end."""
    if first_seconds > 0:
        session.run(SegmentRequest(first, max_seconds=first_seconds))
    if rest_seconds > 0:
        session.run(SegmentRequest(base, max_seconds=rest_seconds))
    return session.status().total_delay


def rollout_costs(
    session: SearchSession,
    space: ActionSpace,
    base: Action,
    epoch_seconds: float,
    seconds_left: float,
    seeds: Sequence[int],
) -> RolloutCosts:
    """Estimate every action's cost from ``session`` without changing it."""
    if base not in space:
        raise ValueError(f"Base action {base} is not in the action space")
    if not seeds:
        raise ValueError("At least one continuation seed is needed")
    first = min(epoch_seconds, seconds_left)
    rest = max(0.0, seconds_left - first)
    samples = np.empty((len(space), len(seeds)))
    for row, action in enumerate(space):
        for column, seed in enumerate(seeds):
            trial = session.clone()
            trial.reseed(seed)
            samples[row, column] = continue_with(trial, action, base, first, rest)
    spread = samples.std(axis=1, ddof=1) if len(seeds) > 1 else np.zeros(len(space))
    return RolloutCosts(
        actions=space.actions,
        mean=samples.mean(axis=1),
        sem=spread / math.sqrt(len(seeds)),
        base=base,
    )

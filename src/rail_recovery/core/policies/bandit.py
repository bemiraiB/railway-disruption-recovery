"""Online Thompson-sampling bandit over actions (a BALANCE-inspired baseline).

Purpose:
    Learn during the episode which action pays off, with no offline
    training, as BALANCE does for neighbourhood choice in MAPF-LNS (Phan et
    al., AAAI 2024). The reward is the share of initial delay removed per
    second, so fast and slow actions are compared fairly. With more than one
    replanning order, a first level picks the order and a second the size.

Inputs:
    The action space, optional prior mean rewards per action (the
    "warm-started" variant uses the training sweep's mean rewards) and the
    episode seed for reproducible sampling.

Outputs:
    One :class:`Decision` per epoch; arm statistics in :attr:`arms`.

Example:
    >>> bandit = ThompsonBanditController(ActionSpace.grid([4, 8, 16], ["random"]))
    >>> bandit.reset(EpisodeContext(budget_seconds=5.0, epochs=8, seed=3))
    >>> bandit.act(first_observation).action in bandit.space
    True
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypeVar

import numpy as np

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.domain import ReplanOrder
from rail_recovery.core.observation import Observation
from rail_recovery.core.policies.base import Decision, EpisodeContext
from rail_recovery.core.session import SegmentOutcome

K = TypeVar("K")

NOISE_FLOOR = 1e-3
#: Noise scale used until two rewards have been seen.
INITIAL_NOISE_SD = 1.0
PRIOR_COUNT = 1.0


def segment_reward(outcome: SegmentOutcome, initial_delay: int) -> float:
    """Share of the initial delay removed per second of the segment."""
    drop = (outcome.delay_before - outcome.delay_after) / max(1, initial_delay)
    return drop / max(outcome.seconds, 1e-3)


@dataclass
class GaussianArm:
    """Posterior over one arm's mean reward (known-variance Gaussian model)."""

    prior_mean: float = 0.0
    count: int = 0
    total: float = 0.0

    def posterior(self, noise_sd: float) -> tuple[float, float]:
        """Posterior mean and standard deviation."""
        weight = PRIOR_COUNT + self.count
        mean = (PRIOR_COUNT * self.prior_mean + self.total) / weight
        return mean, noise_sd / math.sqrt(weight)

    def update(self, reward: float) -> None:
        """Add one observed reward."""
        self.count += 1
        self.total += reward


class ThompsonBanditController:
    """Gaussian Thompson sampling, re-started for every episode."""

    epochs: int | None = None

    def __init__(
        self,
        space: ActionSpace,
        prior_means: Mapping[str, float] | None = None,
        name: str = "bandit",
    ) -> None:
        """Choose among ``space``; ``prior_means`` maps action names to mean rewards."""
        self.space = space
        self.name = name
        self._priors = dict(prior_means or {})
        self._orders = tuple(dict.fromkeys(action.order for action in space))
        self._rng = np.random.default_rng(0)
        self.arms: dict[Action, GaussianArm] = {}
        self.order_arms: dict[ReplanOrder, GaussianArm] = {}
        self._rewards: list[float] = []

    def reset(self, context: EpisodeContext) -> None:
        """Forget the last episode and seed the sampler."""
        self._rng = np.random.default_rng(context.seed)
        self.arms = {a: GaussianArm(self._priors.get(a.name, 0.0)) for a in self.space}
        self.order_arms = {
            order: GaussianArm(
                max(arm.prior_mean for a, arm in self.arms.items() if a.order is order)
            )
            for order in self._orders
        }
        self._rewards = []

    def _noise_sd(self) -> float:
        if len(self._rewards) < 2:
            return INITIAL_NOISE_SD
        return max(NOISE_FLOOR, float(np.std(self._rewards)))

    def _sample(self, arms: Mapping[K, GaussianArm]) -> K:
        noise = self._noise_sd()
        draws = {key: self._rng.normal(*arm.posterior(noise)) for key, arm in arms.items()}
        return max(draws, key=lambda key: draws[key])

    def act(self, observation: Observation) -> Decision:
        """Sample an order (if several), then a size within it."""
        candidates: Mapping[Action, GaussianArm] = self.arms
        if len(self._orders) > 1:
            order = self._sample(self.order_arms)
            candidates = {a: arm for a, arm in self.arms.items() if a.order is order}
        action = self._sample(candidates)
        return Decision(action)

    def observe(self, observation: Observation) -> None:
        """Credit the last segment's reward to the arm that produced it."""
        action, outcome = observation.last_action, observation.last_outcome
        if action is None or outcome is None or outcome.iterations == 0:
            return
        reward = segment_reward(outcome, observation.status.initial_delay)
        self._rewards.append(reward)
        self.arms[action].update(reward)
        if len(self._orders) > 1:
            self.order_arms[action.order].update(reward)

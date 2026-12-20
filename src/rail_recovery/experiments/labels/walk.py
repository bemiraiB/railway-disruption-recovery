"""State walk: visit the epochs of one episode and label every state.

Purpose:
    Produce training rows (design: Training method, step 3). The walk runs
    an episode epoch by epoch with the same clock rule as the real episode
    loop. At each state it computes rollout costs for every action, then
    moves on with the teacher's action (with probability
    ``follow_probability``), a random action, or, for DAgger, the action of
    a learned controller. With ``follow_probability = 1`` it is the teacher
    policy itself, which the evaluation uses as an upper reference.

Inputs:
    A session factory, the action space, the base action, budget, epochs,
    continuation seeds, a random generator and optionally a controller.

Outputs:
    A :class:`WalkResult` with one row per labelled state (columns as in
    ``labels.csv``) and the delay left at the deadline.

Example:
    >>> result = walk_episode(make, space, Action(16), budget_seconds=1.0, epochs=8,
    ...                       continuation_seeds=3, rng=np.random.default_rng(0))
    >>> len(result.rows) <= 8
    True
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.features import FEATURE_NAMES, extract_features
from rail_recovery.core.observation import ObservationTracker
from rail_recovery.core.policies.base import Controller, EpisodeContext
from rail_recovery.core.session import SearchSession, SegmentRequest
from rail_recovery.experiments.labels.rollout import rollout_costs

FloatArray = NDArray[np.float64]


@dataclass
class WalkResult:
    """Labelled rows of one walk and the delay it ended with."""

    rows: list[dict[str, Any]] = field(default_factory=list)
    final_delay: int = 0
    initial_delay: int = 0


def _row(
    tag: dict[str, Any], epoch: int, features: FloatArray, costs: Any, next_action: Action
) -> dict[str, Any]:
    row: dict[str, Any] = {**tag, "epoch": epoch}
    row["state_id"] = f"{tag['scenario_seed']}-{tag['budget_seconds']:g}-{epoch}"
    row.update({f"f_{name}": float(v) for name, v in zip(FEATURE_NAMES, features, strict=True)})
    for index, action in enumerate(costs.actions):
        row[f"cost_{action.name}"] = float(costs.mean[index])
        row[f"sem_{action.name}"] = float(costs.sem[index])
    row["base_action"] = costs.base.name
    row["teacher_action"] = costs.teacher_action.name
    row["next_action"] = next_action.name
    return row


def walk_episode(
    make_session: Callable[[], SearchSession],
    space: ActionSpace,
    base: Action,
    budget_seconds: float,
    epochs: int,
    continuation_seeds: int,
    rng: np.random.Generator,
    follow_probability: float = 0.7,
    controller: Controller | None = None,
    tag: dict[str, Any] | None = None,
    clock: Callable[[], float] = time.perf_counter,
) -> WalkResult:
    """Walk one episode, labelling each epoch's starting state."""
    t0 = clock()
    session = make_session()
    used = clock() - t0
    tag = {"budget_seconds": budget_seconds, "scenario_seed": 0, **(tag or {})}
    if controller is not None:
        controller.reset(EpisodeContext(budget_seconds, epochs, int(rng.integers(1 << 31))))
    tracker = ObservationTracker(budget_seconds, epochs)
    result = WalkResult(initial_delay=session.status().total_delay)
    for epoch in range(epochs):
        epoch_end = (epoch + 1) * budget_seconds / epochs
        epoch_seconds = epoch_end - used
        if epoch_seconds <= 0:
            continue
        status = session.status()
        observation = tracker.observe(epoch, budget_seconds - used, status)
        features = extract_features(observation, base.group_size)
        seeds = tuple(int(x) for x in rng.integers(1 << 31, size=continuation_seeds))
        costs = rollout_costs(session, space, base, epoch_seconds, budget_seconds - used, seeds)
        if controller is not None:
            chosen = controller.act(observation).action
        elif rng.random() < follow_probability:
            chosen = costs.teacher_action
        else:
            chosen = space.actions[int(rng.integers(len(space)))]
        result.rows.append(_row(tag, epoch, features, costs, chosen))
        outcome = session.run(SegmentRequest(chosen, max_seconds=epoch_seconds))
        tracker.record(chosen, outcome)
        if controller is not None:
            feedback = tracker.observe(epoch + 1, budget_seconds - epoch_end, session.status())
            controller.observe(feedback)
        used = epoch_end
    result.final_delay = session.status().total_delay
    return result

"""Feature vector of an observation, in a fixed, versioned order.

Purpose:
    Turn an :class:`Observation` into the 12 numbers the learned controller
    reads (design: Observation features), with guards for empty histories,
    zero delays and logs of zero, and a schema version that model files must
    match.

Inputs:
    An :class:`Observation` and the group size to report before any segment
    has run (the base action's size).

Outputs:
    A ``float64`` NumPy array of length ``len(FEATURE_NAMES)``.

Example:
    >>> x = extract_features(observation, default_group_size=8)
    >>> x.shape
    (12,)
    >>> dict(zip(FEATURE_NAMES, x))["budget_fraction_left"] <= 1.0
    True
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

from rail_recovery.core.observation import Observation

FloatArray = NDArray[np.float64]

FEATURE_SCHEMA_VERSION = 1

FEATURE_NAMES: tuple[str, ...] = (
    "budget_fraction_left",
    "log10_budget",
    "delay_ratio",
    "log1p_delay",
    "delayed_share",
    "max_delay_share",
    "last_drop",
    "last_accept_rate",
    "last_fail_rate",
    "log10_last_iterations",
    "log2_last_group_size",
    "epochs_since_improvement",
)

_EPSILON = 1e-3


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def extract_features(observation: Observation, default_group_size: int) -> FloatArray:
    """Feature vector of ``observation`` in :data:`FEATURE_NAMES` order."""
    status = observation.status
    delays = status.train_delays
    total = float(status.total_delay)
    outcome = observation.last_outcome
    drop = accept = fail = 0.0
    iterations = 0
    if outcome is not None:
        drop = _ratio(outcome.delay_before - outcome.delay_after, outcome.delay_before)
        iterations = outcome.iterations
        accept = _ratio(outcome.accepted, iterations)
        fail = _ratio(outcome.failed, iterations)
    last_size = (
        observation.last_action.group_size
        if observation.last_action is not None
        else default_group_size
    )
    values = (
        observation.fraction_left,
        math.log10(max(observation.budget_seconds, _EPSILON)),
        _ratio(total, status.initial_delay),
        math.log1p(max(total, 0.0)),
        _ratio(sum(1 for d in delays if d > 0), status.num_active),
        _ratio(max(delays, default=0), total),
        drop,
        accept,
        fail,
        math.log10(1 + iterations),
        math.log2(max(last_size, 1)),
        float(observation.epochs_since_improvement),
    )
    return np.asarray(values, dtype=np.float64)

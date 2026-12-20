"""Training data from one or more ``labels.csv`` files.

Purpose:
    Turn label rows into arrays: features ``X``, per-action regret targets
    ``R`` (``(c(a) - min c) / c(base)``, design: Training method, step 4),
    and the scenario of each row for grouped cross-validation. Several files
    (teacher walk plus DAgger round) are concatenated; all must share the
    same action set and feature names.

Inputs:
    Paths of ``labels.csv`` files.

Outputs:
    A :class:`Dataset`.

Example:
    >>> data = load_dataset(["results/labels/labels.csv"])
    >>> data.features.shape[1], data.regret.shape[1]
    (12, 5)
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from rail_recovery.core.features import FEATURE_NAMES

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class Dataset:
    """Arrays for model fitting."""

    features: FloatArray
    costs: FloatArray
    regret: FloatArray
    groups: FloatArray
    budgets: FloatArray
    action_names: tuple[str, ...]
    sha256: str

    def __len__(self) -> int:
        return int(self.features.shape[0])


def _action_names(columns: Sequence[str]) -> tuple[str, ...]:
    return tuple(column[len("cost_") :] for column in columns if column.startswith("cost_"))


def regret_targets(costs: FloatArray, base_index: NDArray[np.integer[Any]]) -> FloatArray:
    """Per-row regret of every action relative to the base action's cost."""
    base_cost = np.maximum(costs[np.arange(len(costs)), base_index], 1.0)
    regret = (costs - costs.min(axis=1, keepdims=True)) / base_cost[:, None]
    return np.asarray(regret, dtype=np.float64)


def load_dataset(paths: Sequence[str | Path]) -> Dataset:
    """Read and concatenate label files."""
    if not paths:
        raise ValueError("At least one labels file is needed")
    digest = hashlib.sha256()
    frames = []
    for path in paths:
        raw = Path(path).read_bytes()
        digest.update(raw)
        frames.append(pd.read_csv(path))
    actions = _action_names(list(frames[0].columns))
    for frame in frames[1:]:
        if _action_names(list(frame.columns)) != actions:
            raise ValueError("Label files use different action sets")
    labels = pd.concat(frames, ignore_index=True)
    missing = [n for n in FEATURE_NAMES if f"f_{n}" not in labels.columns]
    if missing:
        raise ValueError(f"Label files lack features: {missing}")
    costs = labels[[f"cost_{a}" for a in actions]].to_numpy(dtype=np.float64)
    base_index = labels["base_action"].map({a: i for i, a in enumerate(actions)})
    if base_index.isna().any():
        raise ValueError("A base action is not among the labelled actions")
    return Dataset(
        features=labels[[f"f_{n}" for n in FEATURE_NAMES]].to_numpy(dtype=np.float64),
        costs=costs,
        regret=regret_targets(costs, base_index.to_numpy(dtype=np.int64)),
        groups=labels["scenario_seed"].to_numpy(),
        budgets=labels["budget_seconds"].to_numpy(dtype=np.float64),
        action_names=actions,
        sha256=digest.hexdigest(),
    )

"""Fit, cross-validate and export the controller's cost model.

Purpose:
    Choose between a ridge model (default) and a small MLP by grouped k-fold
    cross-validated offline policy regret: the mean true regret of the
    action each model would pick (ADR-0006). The MLP wins only if it lowers
    that regret by at least ``mlp_margin`` (10 %). The winner is refitted on
    all rows and converted into a NumPy :class:`CostModel`.

Inputs:
    A :class:`Dataset` and a :class:`TrainingConfig`.

Outputs:
    A :class:`ModelBundle` ready for :func:`save_model`, and a report dict
    with every candidate's cross-validated regret.

Example:
    >>> bundle, report = fit_controller(load_dataset(paths), TrainingConfig())
    >>> report["chosen"]
    'ridge(alpha=1)'
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import numpy as np
from numpy.typing import NDArray
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from rail_recovery.core.features import FEATURE_NAMES, FEATURE_SCHEMA_VERSION
from rail_recovery.core.model.artifact import ModelBundle, ModelCard
from rail_recovery.core.model.mlp import CostModel
from rail_recovery.experiments.common.run_info import git_commit
from rail_recovery.experiments.training.dataset import Dataset

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class TrainingConfig:
    """Model-selection settings (defaults as in the contracts page)."""

    ridge_alphas: tuple[float, ...] = (0.1, 1.0, 10.0)
    mlp_hidden: tuple[int, ...] = (32, 32)
    mlp_alpha: float = 1e-3
    mlp_max_iter: int = 2000
    mlp_margin: float = 0.10
    folds: int = 5
    seed: int = 0


def offline_policy_regret(predicted: FloatArray, regret: FloatArray) -> float:
    """Mean true regret of the action with the lowest predicted cost."""
    chosen = np.argmin(predicted, axis=1)
    return float(regret[np.arange(len(regret)), chosen].mean())


def _candidates(config: TrainingConfig) -> dict[str, Pipeline]:
    models: dict[str, Pipeline] = {
        f"ridge(alpha={alpha:g})": make_pipeline(StandardScaler(), Ridge(alpha=alpha))
        for alpha in config.ridge_alphas
    }
    models["mlp"] = make_pipeline(
        StandardScaler(),
        MLPRegressor(
            hidden_layer_sizes=config.mlp_hidden,
            alpha=config.mlp_alpha,
            max_iter=config.mlp_max_iter,
            random_state=config.seed,
        ),
    )
    return models


def cross_validated_regret(model: Pipeline, data: Dataset, folds: int) -> float:
    """Grouped k-fold offline policy regret (folds capped by the number of scenarios)."""
    splits = min(folds, len(np.unique(data.groups)))
    if splits < 2:
        raise ValueError("Cross-validation needs labels from at least two scenarios")
    predicted = np.empty_like(data.regret)
    for train, test in GroupKFold(n_splits=splits).split(data.features, groups=data.groups):
        model.fit(data.features[train], data.regret[train])
        predicted[test] = model.predict(data.features[test])
    return offline_policy_regret(predicted, data.regret)


def to_cost_model(model: Pipeline) -> CostModel:
    """Convert a fitted scaler + ridge/MLP pipeline into NumPy layers."""
    scaler, head = model[0], model[-1]
    if isinstance(head, Ridge):
        layers = [(np.atleast_2d(head.coef_).T, np.atleast_1d(head.intercept_))]
    else:
        layers = list(zip(head.coefs_, head.intercepts_, strict=True))
    return CostModel.from_layers(layers, scaler.mean_, scaler.scale_)


def fit_controller(data: Dataset, config: TrainingConfig) -> tuple[ModelBundle, dict[str, Any]]:
    """Select, refit and export the model; return it with the selection report."""
    scores = {
        name: cross_validated_regret(model, data, config.folds)
        for name, model in _candidates(config).items()
    }
    ridge = min((n for n in scores if n.startswith("ridge")), key=lambda n: scores[n])
    chosen = "mlp" if scores["mlp"] < (1 - config.mlp_margin) * scores[ridge] else ridge
    model = _candidates(config)[chosen].fit(data.features, data.regret)
    cost_model = to_cost_model(model)
    np.testing.assert_allclose(
        cost_model.predict(data.features[:5]), model.predict(data.features[:5]), rtol=1e-6
    )
    card = ModelCard(
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        feature_names=FEATURE_NAMES,
        action_names=data.action_names,
        trained_budgets=tuple(sorted({float(b) for b in data.budgets})),
        model_kind=cost_model.kind,
        labels_sha256=data.sha256,
        git_commit=git_commit(),
        cv_offline_regret=scores[chosen],
        created=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    bundle = ModelBundle(cost_model, card, data.features.min(axis=0), data.features.max(axis=0))
    report = {"cv_offline_regret": scores, "chosen": chosen, "rows": len(data)}
    return bundle, report

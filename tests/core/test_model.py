"""Tests of the cost model, its file format and the learned controller's fallbacks.

Purpose:
    Check NumPy inference, save/load round trips, rejection of inconsistent
    files, and each fallback reason (schema, budget, feature range).

Inputs:
    Small hand-built models in temporary directories.

Outputs:
    Test pass or fail.

Example:
    pytest tests/core/test_model.py
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from rail_recovery.core.actions import Action
from rail_recovery.core.features import FEATURE_NAMES, FEATURE_SCHEMA_VERSION
from rail_recovery.core.model.artifact import (
    ModelBundle,
    ModelCard,
    ModelLoadError,
    load_model,
    save_model,
)
from rail_recovery.core.model.mlp import CostModel
from rail_recovery.core.observation import Observation
from rail_recovery.core.policies import (
    BudgetEntry,
    BudgetTable,
    EpisodeContext,
    LearnedController,
)
from rail_recovery.core.session import SessionStatus

ACTIONS = ("g4-random", "g8-random", "g16-random")
WIDTH = len(FEATURE_NAMES)
TABLE = BudgetTable((BudgetEntry(1.0, "g8-random", 300.0), BudgetEntry(10.0, "g16-random", 250.0)))


def _bundle(prefer: int = 2, layers: int = 1) -> ModelBundle:
    bias = np.zeros(len(ACTIONS))
    bias[prefer] = -1.0
    if layers == 1:
        stack = [(np.zeros((WIDTH, len(ACTIONS))), bias)]
    else:
        stack = [(np.eye(WIDTH, 4), np.zeros(4)), (np.zeros((4, len(ACTIONS))), bias)]
    model = CostModel.from_layers(stack, np.zeros(WIDTH), np.ones(WIDTH))
    card = ModelCard(
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        feature_names=FEATURE_NAMES,
        action_names=ACTIONS,
        trained_budgets=(1.0, 5.0, 10.0),
        model_kind=model.kind,
    )
    return ModelBundle(model, card, np.full(WIDTH, -100.0), np.full(WIDTH, 100.0))


def _observation(budget=5.0):
    status = SessionStatus(100, 200, (60, 40), 2, 0.0, 0)
    return Observation(budget, budget, 0, 8, status)


def test_cost_model_mlp_applies_relu_and_scaling():
    model = CostModel.from_layers(
        [(np.array([[1.0, -1.0]]), np.zeros(2)), (np.array([[1.0], [1.0]]), np.array([0.5]))],
        input_mean=np.array([1.0]),
        input_scale=np.array([2.0]),
    )
    assert model.kind == "mlp"
    assert model.predict(np.array([5.0]))[0] == pytest.approx(2.5)  # relu(2)+relu(-2)+0.5
    assert model.predict(np.array([[5.0], [-3.0]])).shape == (2, 1)


def test_cost_model_rejects_bad_shapes():
    with pytest.raises(ValueError):
        CostModel.from_layers([(np.zeros((3, 2)), np.zeros(2))], np.zeros(4), np.ones(4))


@pytest.mark.parametrize("layers", [1, 2])
def test_save_load_round_trip(tmp_path, layers):
    bundle = _bundle(layers=layers)
    save_model(tmp_path, bundle)
    loaded = load_model(tmp_path)
    assert loaded.card == bundle.card
    features = np.linspace(-1, 1, WIDTH)
    np.testing.assert_allclose(loaded.model.predict(features), bundle.model.predict(features))


def test_load_rejects_mismatched_card(tmp_path):
    bundle = _bundle()
    bad = dataclasses.replace(bundle.card, action_names=ACTIONS[:2])
    save_model(tmp_path, dataclasses.replace(bundle, card=bad))
    with pytest.raises(ModelLoadError):
        load_model(tmp_path)


def test_load_rejects_missing_files(tmp_path):
    with pytest.raises(ModelLoadError):
        load_model(tmp_path)


def test_learned_controller_picks_lowest_cost():
    controller = LearnedController(_bundle(prefer=0), TABLE)
    controller.reset(EpisodeContext(budget_seconds=5.0, epochs=8))
    decision = controller.act(_observation())
    assert decision.action == Action(4)
    assert decision.fallback is None


def test_learned_controller_falls_back_outside_budget_range():
    controller = LearnedController(_bundle(prefer=0), TABLE)
    controller.reset(EpisodeContext(budget_seconds=30.0, epochs=8))
    decision = controller.act(_observation(30.0))
    assert decision == decision.__class__(Action(16), "budget")


def test_learned_controller_falls_back_on_feature_range():
    bundle = _bundle(prefer=0)
    narrow = dataclasses.replace(bundle, feature_min=np.zeros(WIDTH), feature_max=np.zeros(WIDTH))
    controller = LearnedController(narrow, TABLE)
    controller.reset(EpisodeContext(budget_seconds=5.0, epochs=8))
    decision = controller.act(_observation())
    assert decision.fallback == "feature:budget_fraction_left"


def test_learned_controller_falls_back_on_schema_mismatch():
    bundle = _bundle(prefer=0)
    wrong = dataclasses.replace(bundle.card, feature_schema_version=FEATURE_SCHEMA_VERSION + 1)
    controller = LearnedController(dataclasses.replace(bundle, card=wrong), TABLE)
    controller.reset(EpisodeContext(budget_seconds=1.0, epochs=8))
    assert controller.act(_observation(1.0)) == controller.act(_observation(1.0))
    assert controller.act(_observation(1.0)).fallback == "schema"
    with pytest.raises(ValueError):
        controller.predict(_observation(1.0))

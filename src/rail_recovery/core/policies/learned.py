"""The learned, budget-conditioned controller, with safe fallbacks.

Purpose:
    At each epoch, read the observation's features, predict every action's
    expected final delay with the trained cost model, and pick the lowest.
    When the model should not be trusted it falls back to the best fixed
    action for the budget and says why (design: CUJ 3):

    * ``"schema"``: the model's feature schema or actions do not match;
    * ``"budget"``: the budget is outside the trained budget range;
    * ``"feature:<name>"``: a feature is outside its training range widened
      by 25 % of that range on each side.

Inputs:
    A :class:`ModelBundle` and the training sweep's :class:`BudgetTable`;
    then one observation per epoch.

Outputs:
    One :class:`Decision` per epoch, with ``fallback`` set when it fell back.

Example:
    >>> controller = LearnedController(load_model("models/controller-v1"), table)
    >>> controller.reset(EpisodeContext(budget_seconds=5.0, epochs=8))
    >>> controller.act(observation).fallback is None
    True
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.features import FEATURE_NAMES, FEATURE_SCHEMA_VERSION, extract_features
from rail_recovery.core.model.artifact import ModelBundle
from rail_recovery.core.observation import Observation
from rail_recovery.core.policies.base import Decision, EpisodeContext
from rail_recovery.core.policies.budget_table import BudgetTable

FloatArray = NDArray[np.float64]

#: Share of a feature's training range allowed beyond each end.
RANGE_WIDENING = 0.25
#: Relative slack on the trained budget range (absorbs float rounding).
BUDGET_SLACK = 1e-6


def _schema_problem(bundle: ModelBundle) -> str | None:
    card = bundle.card
    if card.feature_schema_version != FEATURE_SCHEMA_VERSION:
        return "feature schema version differs"
    if card.feature_names != FEATURE_NAMES:
        return "feature names differ"
    try:
        ActionSpace.from_names(card.action_names)
    except ValueError as error:
        return f"bad action names: {error}"
    if not card.trained_budgets:
        return "no trained budgets"
    return None


class LearnedController:
    """Chooses the action with the lowest predicted final delay."""

    epochs: int | None = None

    def __init__(self, bundle: ModelBundle, fallback: BudgetTable, name: str = "learned") -> None:
        """Use ``bundle``'s model; fall back to ``fallback``'s best fixed actions."""
        self.bundle = bundle
        self.fallback = fallback
        self.name = name
        self.schema_problem = _schema_problem(bundle)
        card = bundle.card
        self.space = None if self.schema_problem else ActionSpace.from_names(card.action_names)
        span = bundle.feature_max - bundle.feature_min
        self._low = bundle.feature_min - RANGE_WIDENING * span
        self._high = bundle.feature_max + RANGE_WIDENING * span
        budgets = card.trained_budgets or (0.0,)
        self._budget_range = (min(budgets), max(budgets))
        self._base = fallback.action_for(fallback.budgets[0])
        self._budget = 0.0

    def reset(self, context: EpisodeContext) -> None:
        """Remember the budget and its fallback action."""
        self._budget = context.budget_seconds
        self._base = self.fallback.action_for(context.budget_seconds)

    def _check(self, features: FloatArray) -> str | None:
        if self.schema_problem is not None:
            return "schema"
        low, high = self._budget_range
        if not low * (1 - BUDGET_SLACK) <= self._budget <= high * (1 + BUDGET_SLACK):
            return "budget"
        outside = np.flatnonzero((features < self._low) | (features > self._high))
        if outside.size:
            return f"feature:{FEATURE_NAMES[int(outside[0])]}"
        return None

    def predict(self, observation: Observation) -> FloatArray:
        """Predicted final delay of each action (raises if the schema is wrong)."""
        if self.space is None:
            raise ValueError(f"Model cannot be used: {self.schema_problem}")
        features = extract_features(observation, self._base.group_size)
        return self.bundle.model.predict(features)

    def act(self, observation: Observation) -> Decision:
        """Lowest predicted cost, or the budget's fixed action with a reason."""
        features = extract_features(observation, self._base.group_size)
        reason = self._check(features)
        if reason is not None or self.space is None:
            return Decision(self._base, reason or "schema")
        costs = self.bundle.model.predict(features)
        choice: Action = self.space.actions[int(np.argmin(costs))]
        return Decision(choice)

    def observe(self, observation: Observation) -> None:
        """Ignore feedback (the policy is fixed after training)."""

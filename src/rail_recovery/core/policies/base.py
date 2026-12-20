"""The controller interface and the simplest controllers.

Purpose:
    Define what every controller implements (:class:`Controller`), what it
    returns (:class:`Decision`) and what it learns at the start of an episode
    (:class:`EpisodeContext`). Also provides the two fixed baselines: one
    action for every budget, and the best fixed action per budget from the
    training sweep's budget table.

Inputs:
    An :class:`EpisodeContext` once per episode, then one
    :class:`~rail_recovery.core.observation.Observation` per epoch.

Outputs:
    One :class:`Decision` per epoch.

Example:
    >>> controller = BudgetTableController(BudgetTable.load("budget_table.json"))
    >>> controller.reset(EpisodeContext(budget_seconds=5.0, epochs=8))
    >>> controller.act(observation).action.name
    'g16-random'
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from rail_recovery.core.actions import Action
from rail_recovery.core.observation import Observation
from rail_recovery.core.policies.budget_table import BudgetTable


@dataclass(frozen=True)
class EpisodeContext:
    """What a controller knows before the first epoch."""

    budget_seconds: float
    epochs: int
    seed: int = 0


@dataclass(frozen=True)
class Decision:
    """An action, and why the controller fell back if it did (``None`` otherwise)."""

    action: Action
    fallback: str | None = None


class Controller(Protocol):
    """Chooses an action at each decision epoch of an episode."""

    #: Short identifier used in results tables.
    name: str
    #: Number of epochs this controller needs, or ``None`` for the episode default.
    epochs: int | None

    def reset(self, context: EpisodeContext) -> None:
        """Prepare for a new episode."""
        ...

    def act(self, observation: Observation) -> Decision:
        """Choose the action for the epoch that starts now."""
        ...

    def observe(self, observation: Observation) -> None:
        """See the state after the previous epoch's segment (reward feedback)."""
        ...


class FixedController:
    """The same action at every epoch of every episode."""

    epochs: int | None = 1

    def __init__(self, action: Action) -> None:
        """Always choose ``action``."""
        self.action = action
        self.name = f"fixed-{action.name}"

    def reset(self, context: EpisodeContext) -> None:
        """Nothing to prepare."""

    def act(self, observation: Observation) -> Decision:
        """Return the fixed action."""
        return Decision(self.action)

    def observe(self, observation: Observation) -> None:
        """Ignore feedback."""


class BudgetTableController:
    """The best fixed action for the episode's budget (nearest on a log scale)."""

    name = "best_fixed"
    epochs: int | None = 1

    def __init__(self, table: BudgetTable) -> None:
        """Look actions up in ``table``."""
        self.table = table
        self._action = table.action_for(table.budgets[0])

    def reset(self, context: EpisodeContext) -> None:
        """Pick the action for this episode's budget."""
        self._action = self.table.action_for(context.budget_seconds)

    def act(self, observation: Observation) -> Decision:
        """Return the budget's action."""
        return Decision(self._action)

    def observe(self, observation: Observation) -> None:
        """Ignore feedback."""

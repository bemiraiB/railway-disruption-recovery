"""Controller actions: a repair-group size together with a replanning order.

Purpose:
    Name and validate the choices a controller can make at a decision point,
    and keep an ordered action space so models can map output columns to
    actions.

Inputs:
    Group sizes and :class:`~rail_recovery.core.domain.ReplanOrder` values, or
    action names such as ``"g8-random"``.

Outputs:
    Frozen :class:`Action` values and an :class:`ActionSpace`.

Example:
    >>> action = Action.parse("g16-most_delayed_first")
    >>> action.group_size, action.order.value
    (16, 'most_delayed_first')
    >>> ActionSpace.from_names(["g8-random", "g16-random"]).index(action.with_order("random"))
    1
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass

from rail_recovery.core.domain import ReplanOrder

#: Group sizes the controller may choose from (design: Action space).
CANDIDATE_GROUP_SIZES: tuple[int, ...] = (2, 4, 8, 16, 32)

#: Orders that may join the action space if the order check shows they matter.
CANDIDATE_ORDERS: tuple[ReplanOrder, ...] = (
    ReplanOrder.RANDOM,
    ReplanOrder.MOST_DELAYED_FIRST,
    ReplanOrder.SHORTEST_ROUTE_FIRST,
    ReplanOrder.LONGEST_ROUTE_FIRST,
)


@dataclass(frozen=True, order=True)
class Action:
    """One controller choice: replan ``group_size`` trains in ``order``."""

    group_size: int
    order: ReplanOrder = ReplanOrder.RANDOM

    def __post_init__(self) -> None:
        if self.group_size < 1:
            raise ValueError("group_size must be at least 1")

    @property
    def name(self) -> str:
        """Stable identifier, for example ``"g8-random"``."""
        return f"g{self.group_size}-{self.order.value}"

    def with_order(self, order: ReplanOrder | str) -> Action:
        """Return the same group size with another order."""
        return Action(self.group_size, ReplanOrder(order))

    @classmethod
    def parse(cls, name: str) -> Action:
        """Inverse of :attr:`name`; raises ``ValueError`` for malformed names."""
        size, _, order = name.partition("-")
        if not size.startswith("g") or not size[1:].isdigit() or not order:
            raise ValueError(f"Not an action name: {name!r}")
        return cls(int(size[1:]), ReplanOrder(order))

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class ActionSpace:
    """An ordered, duplicate-free tuple of actions."""

    actions: tuple[Action, ...]

    def __post_init__(self) -> None:
        if not self.actions:
            raise ValueError("An action space needs at least one action")
        if len(set(self.actions)) != len(self.actions):
            raise ValueError("Actions in an action space must be unique")

    @classmethod
    def from_names(cls, names: Iterable[str]) -> ActionSpace:
        """Build a space from action names, keeping their order."""
        return cls(tuple(Action.parse(name) for name in names))

    @classmethod
    def grid(cls, group_sizes: Sequence[int], orders: Sequence[ReplanOrder | str]) -> ActionSpace:
        """Every combination of the given sizes and orders, sizes first."""
        return cls(
            tuple(Action(size, ReplanOrder(order)) for size in group_sizes for order in orders)
        )

    @property
    def names(self) -> tuple[str, ...]:
        """Action names in order."""
        return tuple(action.name for action in self.actions)

    def index(self, action: Action) -> int:
        """Position of ``action``; raises ``ValueError`` if it is not in the space."""
        return self.actions.index(action)

    def __contains__(self, action: object) -> bool:
        return action in self.actions

    def __iter__(self) -> Iterator[Action]:
        return iter(self.actions)

    def __len__(self) -> int:
        return len(self.actions)

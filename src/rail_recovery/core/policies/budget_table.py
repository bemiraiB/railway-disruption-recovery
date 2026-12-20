"""The best fixed action for each time budget, learned from a sweep.

Purpose:
    Store which fixed action had the lowest mean delay at each budget on the
    training scenarios, look up the action for any budget (nearest stored
    budget on a log scale), and save or load the table as JSON. The table is
    both the "best fixed per budget" baseline and the controller's fallback.

Inputs:
    Budget entries (budget in seconds, action name, mean delay), or a
    ``budget_table.json`` file written by the sweep.

Outputs:
    A frozen :class:`BudgetTable`; :meth:`BudgetTable.action_for` returns an
    :class:`~rail_recovery.core.actions.Action`.

Example:
    >>> table = BudgetTable((BudgetEntry(1.0, "g8-random", 328.6),
    ...                      BudgetEntry(5.0, "g16-random", 308.1)))
    >>> table.action_for(2.0).name
    'g8-random'
    >>> table.action_for(3.0).name
    'g16-random'
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from rail_recovery.core.actions import Action

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class BudgetEntry:
    """The winning fixed action at one budget."""

    budget_seconds: float
    action: str
    mean_delay: float

    def __post_init__(self) -> None:
        if self.budget_seconds <= 0:
            raise ValueError("budget_seconds must be positive")
        Action.parse(self.action)


@dataclass(frozen=True)
class BudgetTable:
    """Best fixed action per budget, sorted by budget."""

    entries: tuple[BudgetEntry, ...]
    neighbourhood: str = "delay_based"

    def __post_init__(self) -> None:
        if not self.entries:
            raise ValueError("A budget table needs at least one entry")
        ordered = tuple(sorted(self.entries, key=lambda entry: entry.budget_seconds))
        object.__setattr__(self, "entries", ordered)

    @property
    def budgets(self) -> tuple[float, ...]:
        """Stored budgets in increasing order."""
        return tuple(entry.budget_seconds for entry in self.entries)

    def entry_for(self, budget_seconds: float) -> BudgetEntry:
        """Entry whose budget is nearest to ``budget_seconds`` on a log scale."""
        target = math.log(max(budget_seconds, 1e-9))
        return min(
            self.entries,
            key=lambda entry: (abs(math.log(entry.budget_seconds) - target), entry.budget_seconds),
        )

    def action_for(self, budget_seconds: float) -> Action:
        """Best fixed action for ``budget_seconds``."""
        return Action.parse(self.entry_for(budget_seconds).action)

    def to_dict(self) -> dict[str, object]:
        """JSON-ready representation (see the contracts page)."""
        return {
            "schema_version": SCHEMA_VERSION,
            "neighbourhood": self.neighbourhood,
            "entries": [
                {"budget_seconds": e.budget_seconds, "action": e.action, "mean_delay": e.mean_delay}
                for e in self.entries
            ],
        }

    def save(self, path: str | Path) -> Path:
        """Write the table as JSON and return the path."""
        path = Path(path)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path) -> BudgetTable:
        """Read a table written by :meth:`save`; rejects other schema versions."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(
                f"{path}: unsupported budget table schema {data.get('schema_version')}"
            )
        entries = tuple(
            BudgetEntry(float(e["budget_seconds"]), str(e["action"]), float(e["mean_delay"]))
            for e in data["entries"]
        )
        return cls(entries, str(data.get("neighbourhood", "delay_based")))

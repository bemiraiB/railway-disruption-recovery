"""Open-loop schedules: a fixed action sequence per budget, and how to fit one.

Purpose:
    The strongest baseline that ignores the search state. For each budget it
    stores one action per epoch, fitted on training scenarios by coordinate
    descent from the base action (design: Baselines). If the learned
    controller cannot beat this, reading the state is not paying off.

Inputs:
    For the controller: a mapping from budget to an action sequence. For
    fitting: an ``evaluate(schedule) -> mean delay`` function, the candidate
    actions, the base action and the number of epochs.

Outputs:
    A :class:`ScheduleController`; :func:`fit_schedule` returns the best
    sequence found and its score. Schedules save to and load from JSON.

Example:
    >>> best, score = fit_schedule(evaluate, space, base=Action(8), epochs=8)
    >>> controller = ScheduleController({1.0: best})
    >>> controller.reset(EpisodeContext(budget_seconds=1.0, epochs=8))
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path

from rail_recovery.core.actions import Action
from rail_recovery.core.observation import Observation
from rail_recovery.core.policies.base import Decision, EpisodeContext

SCHEDULE_SCHEMA_VERSION = 1

Schedule = tuple[Action, ...]


class ScheduleController:
    """Plays the stored action sequence for the nearest budget (log scale)."""

    name = "schedule"

    def __init__(self, schedules: Mapping[float, Sequence[Action]]) -> None:
        """Use ``schedules``; every sequence must have the same length."""
        if not schedules:
            raise ValueError("At least one schedule is needed")
        lengths = {len(sequence) for sequence in schedules.values()}
        if len(lengths) != 1 or 0 in lengths:
            raise ValueError("All schedules need the same, non-zero number of epochs")
        self.schedules = {float(b): tuple(s) for b, s in sorted(schedules.items())}
        self.epochs: int | None = lengths.pop()
        self._current: Schedule = next(iter(self.schedules.values()))

    def reset(self, context: EpisodeContext) -> None:
        """Pick the sequence for this episode's budget."""
        target = math.log(max(context.budget_seconds, 1e-9))
        budget = min(self.schedules, key=lambda b: (abs(math.log(b) - target), b))
        self._current = self.schedules[budget]

    def act(self, observation: Observation) -> Decision:
        """Action stored for this epoch."""
        return Decision(self._current[min(observation.epoch, len(self._current) - 1)])

    def observe(self, observation: Observation) -> None:
        """Ignore feedback (open loop)."""

    def save(self, path: str | Path) -> Path:
        """Write the schedules as JSON."""
        payload = {
            "schema_version": SCHEDULE_SCHEMA_VERSION,
            "schedules": {
                f"{budget:g}": [action.name for action in sequence]
                for budget, sequence in self.schedules.items()
            },
        }
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> ScheduleController:
        """Read schedules written by :meth:`save`."""
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("schema_version") != SCHEDULE_SCHEMA_VERSION:
            raise ValueError(f"Unsupported schedule schema in {path}")
        return cls(
            {
                float(budget): tuple(Action.parse(name) for name in names)
                for budget, names in payload["schedules"].items()
            }
        )


def fit_schedule(
    evaluate: Callable[[Schedule], float],
    actions: Iterable[Action],
    base: Action,
    epochs: int,
    sweeps: int = 2,
) -> tuple[Schedule, float]:
    """Coordinate descent over epochs, starting from ``base`` everywhere.

    Each sweep visits the epochs in order and, for each, keeps the action
    with the lowest ``evaluate`` score with all other epochs fixed. Ties keep
    the current action, so the result never scores worse than the start.
    """
    candidates = tuple(actions)
    current: Schedule = (base,) * epochs
    best_score = evaluate(current)
    cache: dict[Schedule, float] = {current: best_score}
    for _ in range(sweeps):
        changed = False
        for epoch in range(epochs):
            for action in candidates:
                if action == current[epoch]:
                    continue
                trial = current[:epoch] + (action,) + current[epoch + 1 :]
                if trial not in cache:
                    cache[trial] = evaluate(trial)
                if cache[trial] < best_score:
                    current, best_score, changed = trial, cache[trial], True
        if not changed:
            break
    return current, best_score

"""Settings of a label-generation run, loaded from ``configs/labels/*.yaml``.

Purpose:
    Validate and resolve everything a label run needs: the scenarios, the
    budgets and epochs, the action catalogue from the training sweep, the
    number of continuation seeds, the teacher-follow probability and, for a
    DAgger round, the model whose visited states should be labelled.

Inputs:
    A YAML file (paths inside it are relative to the file).

Outputs:
    A frozen :class:`LabelConfig`.

Example:
    >>> config = load_label_config("configs/labels/train.yaml")
    >>> config.continuation_seeds
    3
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.experiments.common.scenarios import ScenarioSet


@dataclass(frozen=True)
class LabelConfig:
    """Resolved label-run settings."""

    scenarios: ScenarioSet
    budgets_seconds: tuple[float, ...]
    actions_file: Path
    epochs: int = 8
    continuation_seeds: int = 3
    follow_teacher_probability: float = 0.7
    solver_seed: int = 0
    workers: int = 1
    model_dir: Path | None = None

    def __post_init__(self) -> None:
        if not self.budgets_seconds or min(self.budgets_seconds) <= 0:
            raise ValueError("budgets_seconds must be positive")
        if self.epochs < 1 or self.continuation_seeds < 1 or self.workers < 1:
            raise ValueError("epochs, continuation_seeds and workers must be at least 1")
        if not 0.0 <= self.follow_teacher_probability <= 1.0:
            raise ValueError("follow_teacher_probability must be in [0, 1]")

    def catalogue(self) -> dict[str, Any]:
        """The ``actions.json`` written by the training sweep."""
        data: dict[str, Any] = json.loads(self.actions_file.read_text(encoding="utf-8"))
        return data

    def space(self) -> ActionSpace:
        """Action space from the catalogue."""
        return ActionSpace.from_names(self.catalogue()["actions"])

    def base_action(self, budget_seconds: float) -> Action:
        """Base (best fixed) action for ``budget_seconds`` from the catalogue."""
        base = self.catalogue()["base_by_budget"]
        key = min(base, key=lambda b: abs(float(b) - budget_seconds))
        return Action.parse(base[key])

    def to_dict(self) -> dict[str, Any]:
        """Settings for the run record."""
        return {
            "scenarios": self.scenarios.to_dict(),
            "budgets_seconds": list(self.budgets_seconds),
            "actions_file": str(self.actions_file),
            "epochs": self.epochs,
            "continuation_seeds": self.continuation_seeds,
            "follow_teacher_probability": self.follow_teacher_probability,
            "solver_seed": self.solver_seed,
            "workers": self.workers,
            "model_dir": None if self.model_dir is None else str(self.model_dir),
        }


def load_label_config(path: str | Path) -> LabelConfig:
    """Load and validate a label config file."""
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    base = path.parent
    model_dir = data.get("model_dir")
    return LabelConfig(
        scenarios=ScenarioSet.from_mapping(data["scenario_config"], data["scenarios"], base),
        budgets_seconds=tuple(float(b) for b in data["budgets_seconds"]),
        actions_file=(base / data["actions_file"]).resolve(),
        epochs=int(data.get("epochs", 8)),
        continuation_seeds=int(data.get("continuation_seeds", 3)),
        follow_teacher_probability=float(data.get("follow_teacher_probability", 0.7)),
        solver_seed=int(data.get("solver_seed", 0)),
        workers=int(data.get("workers", 1)),
        model_dir=None if model_dir is None else (base / model_dir).resolve(),
    )

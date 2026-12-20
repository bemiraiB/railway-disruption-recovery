"""Settings of a held-out evaluation, loaded from ``configs/evaluation/*.yaml``.

Purpose:
    Name the test scenarios, budgets, solver seeds and methods, and point to
    the artifacts each method needs: the budget table and action catalogue
    from the training sweep, the fitted schedule and the trained model.

Inputs:
    A YAML file (paths inside it are relative to the file).

Outputs:
    A frozen :class:`EvaluationConfig`.

Example:
    >>> config = load_evaluation_config("configs/evaluation/test.yaml")
    >>> config.methods
    ('best_fixed', 'schedule', 'bandit', 'bandit_warm', 'learned')
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from rail_recovery.experiments.common.scenarios import ScenarioSet

#: Methods the evaluation knows how to build (see ``methods.py``).
KNOWN_METHODS = ("best_fixed", "schedule", "bandit", "bandit_warm", "learned")


@dataclass(frozen=True)
class TeacherSettings:
    """Where the (expensive) rollout teacher is also evaluated."""

    scenarios: int = 0
    budgets_seconds: tuple[float, ...] = ()
    continuation_seeds: int = 3


@dataclass(frozen=True)
class EvaluationConfig:
    """Resolved evaluation settings."""

    scenarios: ScenarioSet
    budgets_seconds: tuple[float, ...]
    methods: tuple[str, ...]
    actions_file: Path
    budget_table: Path
    solver_seeds: tuple[int, ...] = (0,)
    schedule: Path | None = None
    model_dir: Path | None = None
    epochs: int = 8
    bandit_epochs: int = 16
    oracle: bool = True
    teacher: TeacherSettings = field(default_factory=TeacherSettings)
    workers: int = 1

    def __post_init__(self) -> None:
        unknown = set(self.methods) - set(KNOWN_METHODS)
        if unknown:
            raise ValueError(f"Unknown methods: {sorted(unknown)}")
        if "best_fixed" not in self.methods:
            raise ValueError("best_fixed is the reference method and must be evaluated")
        if "schedule" in self.methods and self.schedule is None:
            raise ValueError("The schedule method needs a schedule file")
        if "learned" in self.methods and self.model_dir is None:
            raise ValueError("The learned method needs a model_dir")
        if not self.solver_seeds or not self.budgets_seconds or self.workers < 1:
            raise ValueError("solver_seeds and budgets_seconds must not be empty")

    def to_dict(self) -> dict[str, Any]:
        """Settings for the run record."""
        return {
            "scenarios": self.scenarios.to_dict(),
            "budgets_seconds": list(self.budgets_seconds),
            "methods": list(self.methods),
            "solver_seeds": list(self.solver_seeds),
            "actions_file": str(self.actions_file),
            "budget_table": str(self.budget_table),
            "schedule": None if self.schedule is None else str(self.schedule),
            "model_dir": None if self.model_dir is None else str(self.model_dir),
            "epochs": self.epochs,
            "bandit_epochs": self.bandit_epochs,
            "oracle": self.oracle,
            "teacher": {
                "scenarios": self.teacher.scenarios,
                "budgets_seconds": list(self.teacher.budgets_seconds),
                "continuation_seeds": self.teacher.continuation_seeds,
            },
            "workers": self.workers,
        }


def _path(base: Path, value: str | None) -> Path | None:
    return None if value is None else (base / value).resolve()


def load_evaluation_config(path: str | Path) -> EvaluationConfig:
    """Load and validate an evaluation config file."""
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    base = path.parent
    teacher = data.get("teacher") or {}
    return EvaluationConfig(
        scenarios=ScenarioSet.from_mapping(data["scenario_config"], data["scenarios"], base),
        budgets_seconds=tuple(float(b) for b in data["budgets_seconds"]),
        methods=tuple(data["methods"]),
        actions_file=(base / data["actions_file"]).resolve(),
        budget_table=(base / data["budget_table"]).resolve(),
        solver_seeds=tuple(int(s) for s in data.get("solver_seeds", [0])),
        schedule=_path(base, data.get("schedule")),
        model_dir=_path(base, data.get("model_dir")),
        epochs=int(data.get("epochs", 8)),
        bandit_epochs=int(data.get("bandit_epochs", 16)),
        oracle=bool(data.get("oracle", True)),
        teacher=TeacherSettings(
            scenarios=int(teacher.get("scenarios", 0)),
            budgets_seconds=tuple(float(b) for b in teacher.get("budgets_seconds", [])),
            continuation_seeds=int(teacher.get("continuation_seeds", 3)),
        ),
        workers=int(data.get("workers", 1)),
    )

"""Configuration of a fixed-policy budget sweep.

Purpose:
    Load and validate a sweep config from ``configs/sweeps/``: which scenarios,
    which group sizes and replanning orders, which time budgets and solver seeds.

Inputs:
    A YAML file. Its ``scenario_config`` path is relative to the file. The
    policy block accepts ``replan_orders`` (a list) or the older single
    ``replan_order``, a ``neighbourhood`` rule (default ``adaptive``) and an
    ``engine`` (``original`` = MAPF-LNS rules, the default; ``legacy`` = the
    rules of the earlier results).

Outputs:
    A frozen :class:`SweepConfig`.

Example:
    >>> config = load_sweep_config("configs/sweeps/smoke.yaml")
    >>> config.max_budget
    0.2
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from rail_recovery.adapters.flatland.scenarios import ScenarioConfig, load_scenario_config
from rail_recovery.core.domain import Neighbourhood, ReplanOrder, SearchMode


@dataclass(frozen=True)
class SweepConfig:
    """Settings of a budget sweep."""

    scenario_config: Path
    num_scenarios: int
    base_seed: int
    group_sizes: tuple[int, ...]
    time_budgets_seconds: tuple[float, ...]
    neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE
    mode: SearchMode = SearchMode.ORIGINAL
    replan_orders: tuple[ReplanOrder, ...] = (ReplanOrder.RANDOM,)
    solver_seed: int = 0
    solver_seeds: tuple[int, ...] = ()  # several solver seeds per setting; empty = solver_seed
    max_seed_attempts: int = 5
    workers: int = 1
    scenario: ScenarioConfig = field(default_factory=ScenarioConfig, compare=False)

    def __post_init__(self) -> None:
        if self.num_scenarios < 1:
            raise ValueError("num_scenarios must be at least 1")
        if not self.group_sizes or min(self.group_sizes) < 1:
            raise ValueError("group_sizes must be positive integers")
        if not self.replan_orders:
            raise ValueError("replan_orders must not be empty")
        if not self.time_budgets_seconds or min(self.time_budgets_seconds) <= 0:
            raise ValueError("time_budgets_seconds must be positive")
        if self.workers < 1:
            raise ValueError("workers must be at least 1")

    @property
    def seeds(self) -> tuple[int, ...]:
        """Solver seeds to run each setting with."""
        return self.solver_seeds or (self.solver_seed,)

    @property
    def max_budget(self) -> float:
        """Largest time budget; every run uses it."""
        return max(self.time_budgets_seconds)

    def to_dict(self) -> dict[str, Any]:
        """Resolved settings, for the run record."""
        return {
            "scenario_config": str(self.scenario_config),
            "num_scenarios": self.num_scenarios,
            "base_seed": self.base_seed,
            "group_sizes": list(self.group_sizes),
            "replan_orders": [order.value for order in self.replan_orders],
            "time_budgets_seconds": list(self.time_budgets_seconds),
            "neighbourhood": self.neighbourhood.value,
            "engine": self.mode.value,
            "solver_seed": self.solver_seed,
            "solver_seeds": list(self.seeds),
            "max_seed_attempts": self.max_seed_attempts,
            "workers": self.workers,
            "scenario": self.scenario.to_dict(),
        }


def load_sweep_config(path: str | Path) -> SweepConfig:
    """Load a sweep config file."""
    path = Path(path)
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    scenarios = data.get("scenarios", {})
    policy = data.get("policy", {})
    orders = policy.get("replan_orders", [policy.get("replan_order", "random")])
    scenario_path = (path.parent / data["scenario_config"]).resolve()
    return SweepConfig(
        scenario_config=scenario_path,
        num_scenarios=int(scenarios.get("count", 50)),
        base_seed=int(scenarios.get("base_seed", 0)),
        max_seed_attempts=int(scenarios.get("max_seed_attempts", 5)),
        group_sizes=tuple(int(g) for g in policy["group_sizes"]),
        neighbourhood=Neighbourhood(policy.get("neighbourhood", "adaptive")),
        mode=SearchMode(policy.get("engine", "original")),
        replan_orders=tuple(ReplanOrder(order) for order in orders),
        time_budgets_seconds=tuple(float(b) for b in data["time_budgets_seconds"]),
        solver_seed=int(data.get("solver_seed", 0)),
        solver_seeds=tuple(int(s) for s in data.get("solver_seeds", [])),
        workers=int(data.get("workers", 1)),
        scenario=load_scenario_config(scenario_path),
    )

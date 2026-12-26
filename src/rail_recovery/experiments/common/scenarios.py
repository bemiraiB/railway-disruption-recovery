"""Scenario sets shared by the label, gate and evaluation pipelines.

Purpose:
    Describe "which scenarios" once (scenario config, first seed, count)
    and build them lazily inside worker processes, with a per-process cache
    so a worker that runs many jobs on one scenario generates it only once.
    Also builds the session factory each job hands to the episode loop.

Inputs:
    A YAML mapping ``{base_seed, count, max_seed_attempts}`` and the path of
    a scenario config, relative to the experiment config file.

Outputs:
    A :class:`ScenarioSet`; :func:`load_scenario` returns the seed and
    scenario of one slot (or ``(None, None)`` when no seed disrupts).

Example:
    >>> scenarios = ScenarioSet.from_mapping(data, base_dir=Path("configs/labels"))
    >>> seed, scenario = load_scenario(scenarios, 0)
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from rail_recovery.adapters.flatland.scenarios import DisruptionScenario, load_scenario_config
from rail_recovery.adapters.lns.session import CppLnsSession
from rail_recovery.core.domain import Neighbourhood, SearchMode
from rail_recovery.core.session import SearchSession
from rail_recovery.experiments.common.splits import scenario_for_slot


@dataclass(frozen=True)
class ScenarioSet:
    """A scenario config and a contiguous block of scenario slots."""

    scenario_config: Path
    base_seed: int
    count: int
    max_seed_attempts: int = 5

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("A scenario set needs at least one scenario")

    @classmethod
    def from_mapping(
        cls, scenario_config: str | Path, block: Mapping[str, Any], base_dir: Path
    ) -> ScenarioSet:
        """Build from a config's ``scenario_config`` path and ``scenarios`` block."""
        return cls(
            scenario_config=(base_dir / scenario_config).resolve(),
            base_seed=int(block["base_seed"]),
            count=int(block["count"]),
            max_seed_attempts=int(block.get("max_seed_attempts", 5)),
        )

    def to_dict(self) -> dict[str, Any]:
        """Settings for the run record."""
        return {
            "scenario_config": str(self.scenario_config),
            "base_seed": self.base_seed,
            "count": self.count,
            "max_seed_attempts": self.max_seed_attempts,
        }


@lru_cache(maxsize=8)
def load_scenario(
    scenarios: ScenarioSet, index: int
) -> tuple[int | None, DisruptionScenario | None]:
    """Seed and scenario of slot ``index`` (cached per process)."""
    config = load_scenario_config(scenarios.scenario_config)
    return scenario_for_slot(config, scenarios.base_seed, index, scenarios.max_seed_attempts)


def session_factory(scenario: DisruptionScenario, seed: int) -> Callable[[], SearchSession]:
    """Factory that builds a fresh C++ session (and its safe plan) for ``scenario``."""
    # The controller studies so far ran on the earlier rules; keep them so their
    # results stay reproducible. Switch to the defaults (MAPF-LNS rules) when the
    # controller is re-run on the new base.
    return lambda: CppLnsSession.create(
        scenario.problem,
        seed=seed,
        neighbourhood=Neighbourhood.DELAY_BASED,
        mode=SearchMode.LEGACY,
    )

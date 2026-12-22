"""Disruption scenarios: configuration, generation and the resulting snapshot.

A scenario is built from a YAML config and a seed:

1. Flatland 3 generates the rail network, the timetable and the malfunction
   process from the seed.
2. The planner computes a conflict-free plan for all trains (prioritized
   planning followed by a fixed number of LNS iterations, so it does not depend
   on machine speed).
3. Flatland runs the plan. Breakdowns before ``disruption.earliest_step``, or of
   trains that are not on the map yet, are absorbed by delay propagation only.
4. The first breakdown of a train on the map at or after
   ``disruption.earliest_step`` is the disruption. The state at that moment,
   together with the plan the trains were following, is the scenario.

Every step is deterministic, so a config and a seed always give the same scenario.

Purpose:
    Load scenario configs and generate seeded disruption scenarios: the replanning
    problem at the first qualifying breakdown.

Inputs:
    A scenario YAML file (``configs/scenarios/``) and a seed.

Outputs:
    A :class:`DisruptionScenario` with the :class:`RepairProblem`, or
    ``NoDisruptionError``.

Example:
    >>> config = load_scenario_config("configs/scenarios/smoke.yaml")
    >>> scenario = generate_disruption_scenario(config, seed=2)
    >>> scenario.problem.num_active_trains > 0
    True
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml
from flatland.envs.rail_env import RailEnv

from rail_recovery.adapters.flatland.plan_execution import PlanExecutionError, PlanExecutor
from rail_recovery.adapters.flatland.rail_env import build_rail_env, transition_masks
from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import (
    InitialSolution,
    Neighbourhood,
    RepairProblem,
    ReplanOrder,
    SearchMode,
    TrainPath,
)
from rail_recovery.core.settings import SearchSettings


class ScenarioGenerationError(RuntimeError):
    """Raised when a scenario cannot be built from a config and seed."""


class NoDisruptionError(ScenarioGenerationError):
    """Raised when no qualifying breakdown happens before the episode ends."""


@dataclass(frozen=True)
class EnvironmentConfig:
    """Flatland rail network and timetable generation."""

    width: int = 30
    height: int = 30
    number_of_agents: int = 10
    max_num_cities: int = 3
    grid_mode: bool = False
    max_rails_between_cities: int = 2
    max_rail_pairs_in_city: int = 2


@dataclass(frozen=True)
class MalfunctionConfig:
    """Flatland's random breakdown process.

    ``malfunction_rate`` is the rate per train and step; a breakdown lasts
    between ``min_duration`` and ``max_duration`` steps.
    """

    malfunction_rate: float = 0.01
    min_duration: int = 5
    max_duration: int = 20


@dataclass(frozen=True)
class DisruptionConfig:
    """Which breakdown becomes the scenario's disruption."""

    earliest_step: int = 1


@dataclass(frozen=True)
class InitialPlanConfig:
    """Planning of the timetable before any disruption."""

    group_size: int = 8
    max_iterations: int = 100
    #: If set, plan the timetable instead with this many seconds of MAPF-LNS
    #: (original rules, adaptive neighbourhoods). Time-limited, so not bit-for-bit
    #: reproducible across machines: save the generated problems.
    polish_seconds: float | None = None


@dataclass(frozen=True)
class PlanningConfig:
    """Limits shared by all solver runs on the scenario."""

    horizon_factor: float = 3.0


@dataclass(frozen=True)
class ScenarioConfig:
    """Everything needed to generate scenarios, apart from the seed."""

    environment: EnvironmentConfig = field(default_factory=EnvironmentConfig)
    malfunctions: MalfunctionConfig = field(default_factory=MalfunctionConfig)
    disruption: DisruptionConfig = field(default_factory=DisruptionConfig)
    initial_plan: InitialPlanConfig = field(default_factory=InitialPlanConfig)
    planning: PlanningConfig = field(default_factory=PlanningConfig)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScenarioConfig:
        """Build a config from a nested mapping, rejecting unknown keys."""
        sections = {f.name: f for f in fields(cls)}
        unknown = set(data) - set(sections)
        if unknown:
            raise ValueError(f"Unknown scenario config sections: {sorted(unknown)}")
        values = {}
        for name, section in sections.items():
            section_type: Any = section.default_factory
            values[name] = _build_section(section_type, data.get(name) or {}, name)
        return cls(**values)

    def to_dict(self) -> dict[str, dict[str, Any]]:
        """Return the config as a nested mapping."""
        return {f.name: _section_to_dict(getattr(self, f.name)) for f in fields(self)}


def _build_section(section_type: Any, values: dict[str, Any], name: str) -> Any:
    allowed = {f.name for f in fields(section_type)}
    unknown = set(values) - allowed
    if unknown:
        raise ValueError(f"Unknown keys in scenario config section '{name}': {sorted(unknown)}")
    return section_type(**values)


def _section_to_dict(section: Any) -> dict[str, Any]:
    return {f.name: getattr(section, f.name) for f in fields(section)}


def load_scenario_config(path: str | Path) -> ScenarioConfig:
    """Load a :class:`ScenarioConfig` from a YAML file."""
    with Path(path).open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return ScenarioConfig.from_dict(data)


@dataclass(frozen=True)
class DisruptionScenario:
    """The situation right after a breakdown, ready for the replanner."""

    seed: int
    time_step: int
    problem: RepairProblem
    broken_trains: tuple[int, ...]
    breakdown_steps: tuple[int, ...]
    max_episode_steps: int
    absorbed_breakdowns: int
    environment: RailEnv | None = field(default=None, repr=False, compare=False)

    @property
    def num_trains(self) -> int:
        """Total number of trains in the scenario."""
        return len(self.problem.trains)

    @property
    def num_active_trains(self) -> int:
        """Trains that have not reached their target at the disruption."""
        return self.problem.num_active_trains


def generate_disruption_scenario(
    config: ScenarioConfig, seed: int, *, keep_environment: bool = False
) -> DisruptionScenario:
    """Generate the disruption scenario for ``seed``.

    Args:
        config: Environment, malfunction and planning settings.
        seed: Seed for the rail network, timetable, malfunctions and planner.
        keep_environment: Keep the Flatland environment, paused at the
            disruption, on the returned scenario (for validation and debugging).

    Raises:
        NoDisruptionError: If no qualifying breakdown happens.
        ScenarioGenerationError: If the timetable cannot be planned.
    """
    env = build_rail_env(config.environment, config.malfunctions, seed)
    masks = transition_masks(env)
    executor = PlanExecutor(env, masks)
    max_steps = int(env._max_episode_steps)
    horizon = int(config.planning.horizon_factor * max_steps)

    def problem_now(paths: tuple[TrainPath | None, ...] | None) -> RepairProblem:
        return RepairProblem(
            height=env.height,
            width=env.width,
            transitions=masks,
            current_time=executor.time,
            horizon=max(horizon, executor.time + 1),
            trains=executor.snapshot(paths),
        )

    if config.initial_plan.polish_seconds:
        timetable_settings = SearchSettings(
            group_size=config.initial_plan.group_size,
            time_budget_seconds=config.initial_plan.polish_seconds,
            neighbourhood=Neighbourhood.ADAPTIVE,
            seed=seed,
            mode=SearchMode.ORIGINAL,
        )
    else:
        timetable_settings = SearchSettings(
            group_size=config.initial_plan.group_size,
            max_iterations=config.initial_plan.max_iterations,
            neighbourhood=Neighbourhood.DELAY_BASED,
            replan_order=ReplanOrder.RANDOM,
            seed=seed,
            # The timetable generator is part of the test bench, not the method under
            # study: keep the earlier rules so seeded scenarios stay exactly the same.
            mode=SearchMode.LEGACY,
        )
    timetable = solve(problem_now(None), timetable_settings, InitialSolution.PRIORITIZED_PLANNING)
    if not timetable.success:
        raise ScenarioGenerationError(f"Seed {seed}: no initial plan ({timetable.message})")
    paths = timetable.paths

    absorbed = 0
    while not executor.episode_done:
        report = executor.step(paths)
        if not report.is_disrupted:
            continue
        if not report.new_malfunctions:
            raise PlanExecutionError(
                f"Seed {seed}: trains {report.deviations} left the plan at step "
                f"{report.time} without a malfunction"
            )
        if executor.episode_done:  # step() can end the episode
            break  # type: ignore[unreachable]

        problem = problem_now(paths)
        on_map = [h for h in report.new_malfunctions if env.agents[h].position is not None]
        if report.time >= config.disruption.earliest_step and on_map:
            durations = tuple(
                int(env.agents[h].malfunction_handler.malfunction_down_counter) + 1 for h in on_map
            )
            return DisruptionScenario(
                seed=seed,
                time_step=report.time,
                problem=problem,
                broken_trains=tuple(on_map),
                breakdown_steps=durations,
                max_episode_steps=max_steps,
                absorbed_breakdowns=absorbed,
                environment=env if keep_environment else None,
            )

        repaired = solve(
            problem,
            SearchSettings(group_size=1, max_iterations=0, seed=seed),
            InitialSolution.DELAY_PROPAGATION,
        )
        if not repaired.success:
            raise ScenarioGenerationError(
                f"Seed {seed}: delay propagation failed ({repaired.message})"
            )
        paths = repaired.paths
        absorbed += 1

    raise NoDisruptionError(f"Seed {seed}: no qualifying breakdown before the episode ended")

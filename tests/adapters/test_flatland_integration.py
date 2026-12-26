"""End-to-end tests against the Flatland 3 simulator.

Purpose:
    Test end to end against Flatland 3: configs load, movement actions match, repaired
    plans run exactly, and the sweep writes its outputs.

Inputs:
    Configs in ``configs/`` and Flatland-generated scenarios.

Outputs:
    Test pass or fail (skipped without Flatland).

Example:
    pytest tests/adapters/test_flatland_integration.py -m sim
"""

import pandas as pd
import pytest

pytest.importorskip("flatland")

from flatland.envs.malfunction_generators import NoMalfunctionGen  # noqa: E402
from flatland.envs.rail_env_action import RailEnvActions  # noqa: E402
from flatland.envs.step_utils import env_utils  # noqa: E402
from tests.paths import CONFIGS  # noqa: E402

from rail_recovery.adapters.flatland.plan_execution import PlanExecutor  # noqa: E402
from rail_recovery.adapters.flatland.rail_env import movement_action, position_state  # noqa: E402
from rail_recovery.adapters.flatland.scenarios import (  # noqa: E402
    NoDisruptionError,
    ScenarioConfig,
    generate_disruption_scenario,
    load_scenario_config,
)
from rail_recovery.adapters.lns.pricing import solve_priced  # noqa: E402
from rail_recovery.adapters.lns.solver import solve  # noqa: E402
from rail_recovery.core.domain import Neighbourhood, ReplanOrder  # noqa: E402
from rail_recovery.core.pricing import PricedRepairSettings, PricingSettings  # noqa: E402
from rail_recovery.core.settings import SearchSettings  # noqa: E402
from rail_recovery.experiments.sweep.config import load_sweep_config  # noqa: E402
from rail_recovery.experiments.sweep.runner import run_sweep  # noqa: E402

pytestmark = pytest.mark.sim


def first_scenario(config, start_seed=1, keep_environment=False):
    for seed in range(start_seed, start_seed + 20):
        try:
            return generate_disruption_scenario(config, seed, keep_environment=keep_environment)
        except NoDisruptionError:
            continue
    pytest.fail("no seed produced a disruption")


def test_configs_load():
    for path in (CONFIGS / "scenarios").glob("*.yaml"):
        assert isinstance(load_scenario_config(path), ScenarioConfig)
    for path in (CONFIGS / "sweeps").glob("*.yaml"):
        sweep = load_sweep_config(path)
        assert sweep.scenario_config.exists()


def test_unknown_config_keys_are_rejected():
    with pytest.raises(ValueError):
        ScenarioConfig.from_dict({"environment": {"widht": 30}})
    with pytest.raises(ValueError):
        ScenarioConfig.from_dict({"enviroment": {}})


def test_movement_actions_match_flatland(smoke_scenario_config):
    scenario = first_scenario(smoke_scenario_config, keep_environment=True)
    env = scenario.environment
    executor = PlanExecutor(env)
    width = env.width
    checked = 0
    for row in range(env.height):
        for column in range(env.width):
            for heading in range(4):
                state = position_state((row, column), heading, width)
                mask = int(executor.masks[state])
                for direction in range(4):
                    if not mask & (1 << direction):
                        continue
                    following = None
                    for action in (
                        RailEnvActions.MOVE_LEFT,
                        RailEnvActions.MOVE_FORWARD,
                        RailEnvActions.MOVE_RIGHT,
                    ):
                        position, new_heading = env_utils.apply_action_independent(
                            action, env.rail, (row, column), heading
                        )
                        if new_heading == direction:
                            following = position_state(position, new_heading, width)
                            break
                    assert following is not None
                    action = movement_action(state, following, executor.masks, width)
                    position, new_heading = env_utils.apply_action_independent(
                        action, env.rail, (row, column), heading
                    )
                    assert position_state(position, new_heading, width) == following
                    checked += 1
    assert checked > 0


def test_scenario_generation_is_deterministic(smoke_scenario_config):
    first = first_scenario(smoke_scenario_config)
    second = generate_disruption_scenario(smoke_scenario_config, first.seed)
    assert first.time_step == second.time_step
    assert first.broken_trains == second.broken_trains
    assert first.problem.trains == second.problem.trains
    assert first.num_active_trains > 0


@pytest.mark.parametrize("neighbourhood", list(Neighbourhood))
def test_repaired_plan_runs_exactly_in_flatland(smoke_scenario_config, neighbourhood):
    for start_seed in (1, 30):
        scenario = first_scenario(smoke_scenario_config, start_seed, keep_environment=True)
        result = solve(
            scenario.problem,
            SearchSettings(
                group_size=3,
                max_iterations=100,
                neighbourhood=neighbourhood,
                replan_order=ReplanOrder.MOST_DELAYED_FIRST,
                seed=scenario.seed,
            ),
        )
        assert result.success
        assert result.final_delay <= result.initial_delay

        env = scenario.environment
        env.malfunction_generator = NoMalfunctionGen()
        executor = PlanExecutor(env)
        while not executor.episode_done:
            report = executor.step(result.paths)
            assert not report.is_disrupted, report
        for agent, path in zip(env.agents, result.paths, strict=True):
            if path is not None and path.arrival_time <= executor.time:
                assert agent.arrival_time == path.arrival_time


@pytest.mark.parametrize("pricing", [PricingSettings.paper(), PricingSettings.trains()])
def test_priced_plan_runs_exactly_in_flatland(smoke_scenario_config, pricing):
    for start_seed in (1, 30):
        scenario = first_scenario(smoke_scenario_config, start_seed, keep_environment=True)
        result, runs = solve_priced(scenario.problem, PricedRepairSettings(0.5, pricing))
        assert all(run.feasible for run in runs)
        env = scenario.environment
        env.malfunction_generator = NoMalfunctionGen()
        executor = PlanExecutor(env)
        while not executor.episode_done:
            report = executor.step(result.paths)
            assert not report.is_disrupted, report


def test_smoke_sweep_writes_table_and_figure(tmp_path):
    config = load_sweep_config(CONFIGS / "sweeps" / "smoke.yaml")
    summary = run_sweep(config, tmp_path)
    results = pd.read_csv(tmp_path / "results.csv")
    expected_rows = (
        config.num_scenarios * len(config.group_sizes) * len(config.time_budgets_seconds)
    )
    assert len(results) == expected_rows
    assert (results["total_delay"] <= results["initial_delay"]).all()
    assert len(summary) == len(config.group_sizes) * len(config.time_budgets_seconds)
    for name in ("summary.csv", "anytime_curves.csv", "sweep.png", "run_info.json"):
        assert (tmp_path / name).exists()

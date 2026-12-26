"""Run a fixed-policy budget sweep over many disruption scenarios.

Purpose:
    For every scenario and every (group size, replanning order), repair the
    disruption once with the largest budget and read the result for each
    smaller budget off the anytime curve. This is exact for a fixed policy,
    because its choices ignore the budget: stopping at time ``b`` gives the
    incumbent the curve shows at ``b``.

Inputs:
    A :class:`~rail_recovery.experiments.sweep.config.SweepConfig` and an
    output folder.

Outputs:
    In the output folder: ``results.csv`` (one row per scenario, setting and
    budget), ``summary.csv``, ``budget_table.json``, ``anytime_curves.csv``,
    ``sweep.png`` and ``run_info.json``. Returns the summary DataFrame.

Example:
    >>> config = load_sweep_config("configs/sweeps/smoke.yaml")
    >>> summary = run_sweep(config, "results/smoke")
"""

from __future__ import annotations

import json
import logging
import math
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from itertools import product
from pathlib import Path
from typing import Any

import pandas as pd

from rail_recovery.adapters.flatland.scenarios import DisruptionScenario
from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import InitialSolution, RepairResult, ReplanOrder
from rail_recovery.core.metrics import delay_at_budget, delay_reduction, incumbent_at
from rail_recovery.core.policies.fixed import FixedPolicy
from rail_recovery.experiments.common.run_info import write_run_info
from rail_recovery.experiments.common.splits import scenario_for_slot
from rail_recovery.experiments.sweep.config import SweepConfig
from rail_recovery.experiments.sweep.summary import (
    action_catalogue,
    best_fixed_per_budget,
    summarise,
)

LOGGER = logging.getLogger("rail_recovery.sweep")


@dataclass
class ScenarioOutcome:
    """Rows produced for one scenario slot."""

    scenario_index: int
    seed: int | None
    results: list[dict[str, Any]] = field(default_factory=list)
    curves: list[dict[str, Any]] = field(default_factory=list)
    skipped_reason: str | None = None


def run_scenario(
    config: SweepConfig, scenario_index: int, solver_seed: int | None = None
) -> ScenarioOutcome:
    """Generate scenario ``scenario_index`` and repair it with every fixed setting.

    The search seed is ``solver_seed + scenario_index`` (default: the config's seed).
    """
    base = config.solver_seed if solver_seed is None else solver_seed
    seed, scenario = scenario_for_slot(
        config.scenario, config.base_seed, scenario_index, config.max_seed_attempts
    )
    if scenario is None or seed is None:
        return ScenarioOutcome(scenario_index, None, skipped_reason="no disruption")

    outcome = ScenarioOutcome(scenario_index, seed)
    for group_size, order in product(config.group_sizes, config.replan_orders):
        policy = FixedPolicy(group_size, config.neighbourhood, order, config.mode)
        settings = policy.search_settings(config.max_budget, base + scenario_index)
        result = solve(scenario.problem, settings, InitialSolution.DELAY_PROPAGATION)
        if not result.success:
            raise RuntimeError(f"Seed {seed}, {policy.name}: {result.message}")
        for point in result.curve:
            outcome.curves.append(
                {
                    "scenario_index": scenario_index,
                    "scenario_seed": seed,
                    "group_size": group_size,
                    "replan_order": order.value,
                    "solver_seed": base,
                    "elapsed_seconds": point.elapsed_seconds,
                    "iteration": point.iteration,
                    "total_delay": point.total_delay,
                }
            )
        for budget in config.time_budgets_seconds:
            row = _result_row(scenario, scenario_index, seed, policy, order, budget, result)
            row["solver_seed"] = base
            outcome.results.append(row)
    return outcome


def _result_row(
    scenario: DisruptionScenario,
    scenario_index: int,
    seed: int,
    policy: FixedPolicy,
    order: ReplanOrder,
    budget: float,
    result: RepairResult,
) -> dict[str, Any]:
    incumbent = incumbent_at(result.curve, budget)
    delay = delay_at_budget(result.curve, budget)
    return {
        "scenario_index": scenario_index,
        "scenario_seed": seed,
        "disruption_step": scenario.time_step,
        "num_trains": scenario.num_trains,
        "num_active_trains": scenario.num_active_trains,
        "broken_trains": " ".join(map(str, scenario.broken_trains)),
        "breakdown_steps": " ".join(map(str, scenario.breakdown_steps)),
        "policy": policy.name,
        "group_size": policy.group_size,
        "effective_group_size": min(policy.group_size, scenario.num_active_trains),
        "neighbourhood": policy.neighbourhood.value,
        "replan_order": order.value,
        "time_budget_seconds": budget,
        "initial_delay": result.initial_delay,
        "total_delay": delay,
        "delay_reduction": delay_reduction(result.initial_delay, delay),
        "best_found_seconds": math.nan if incumbent is None else incumbent.elapsed_seconds,
        "run_iterations": result.iterations,
        "run_seconds": result.runtime_seconds,
    }


def run_sweep(config: SweepConfig, output_dir: str | Path, *, plot: bool = True) -> pd.DataFrame:
    """Run the sweep, write all outputs to ``output_dir`` and return the summary."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    LOGGER.info(
        "Sweep: %d scenarios x %d sizes x %d orders, budgets %s s, %d worker(s)",
        config.num_scenarios,
        len(config.group_sizes),
        len(config.replan_orders),
        ", ".join(f"{b:g}" for b in config.time_budgets_seconds),
        config.workers,
    )

    outcomes: list[ScenarioOutcome] = []
    tasks = list(product(range(config.num_scenarios), config.seeds))
    if config.workers == 1:
        for index, seed in tasks:
            outcomes.append(_report(run_scenario(config, index, seed), len(outcomes) + 1, config))
    else:
        with ProcessPoolExecutor(max_workers=config.workers) as pool:
            futures = [pool.submit(run_scenario, config, index, seed) for index, seed in tasks]
            for future in as_completed(futures):
                outcomes.append(_report(future.result(), len(outcomes) + 1, config))
    outcomes.sort(key=lambda outcome: outcome.scenario_index)
    skipped = sorted({outcome.scenario_index for outcome in outcomes if outcome.skipped_reason})

    results = pd.DataFrame([row for outcome in outcomes for row in outcome.results])
    curves = pd.DataFrame([row for outcome in outcomes for row in outcome.curves])
    if results.empty:
        raise RuntimeError("No scenario produced a disruption; check the scenario config")

    summary = summarise(results)
    results.to_csv(output_dir / "results.csv", index=False)
    summary.to_csv(output_dir / "summary.csv", index=False)
    curves.to_csv(output_dir / "anytime_curves.csv", index=False)
    table = best_fixed_per_budget(summary, config.neighbourhood.value)
    table.save(output_dir / "budget_table.json")
    catalogue = action_catalogue(results, table)
    (output_dir / "actions.json").write_text(json.dumps(catalogue, indent=2) + "\n", "utf-8")
    if plot:
        from rail_recovery.experiments.reporting.plotting import plot_sweep

        first_order = config.replan_orders[0].value
        plot_sweep(
            results[results["replan_order"] == first_order],
            curves[curves["replan_order"] == first_order],
            output_dir / "sweep.png",
        )

    elapsed = time.perf_counter() - started
    write_run_info(
        output_dir,
        config.to_dict(),
        elapsed,
        extra={"skipped_scenarios": skipped},
        stage="sweep",
        metrics={f"best_mean_delay.{e.budget_seconds:g}s": e.mean_delay for e in table.entries},
    )
    LOGGER.info("Done in %.1f s. Results in %s", elapsed, output_dir)
    return summary


def _report(outcome: ScenarioOutcome, done: int, config: SweepConfig) -> ScenarioOutcome:
    if outcome.skipped_reason:
        LOGGER.warning(
            "[%d/%d] scenario %d skipped: %s",
            done,
            config.num_scenarios * len(config.seeds),
            outcome.scenario_index,
            outcome.skipped_reason,
        )
    else:
        first = outcome.results[0]
        LOGGER.info(
            "[%d/%d] scenario %d (seed %d): breakdown at step %d, initial delay %d",
            done,
            config.num_scenarios * len(config.seeds),
            outcome.scenario_index,
            outcome.seed,
            first["disruption_step"],
            first["initial_delay"],
        )
    return outcome

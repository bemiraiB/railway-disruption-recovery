"""Gates 0 and 1: measure the noise floor and check whether replanning order matters.

Purpose:
    Cheap go/no-go checks before the expensive label run (design: Stage
    gates). Every listed fixed action runs on development scenarios with
    several solver seeds through the same episode loop as the evaluation.

    * Gate 0 (noise): per scenario, the standard deviation of final delay
      across seeds; its mean per action and budget is the noise floor.
    * Gate 1 (order): for each group size and budget, the spread (max -
      min) of mean delay across orders. Order joins the action space only
      if that spread exceeds the noise floor at some budget.

    Gate 2 (teacher headroom) is an ordinary evaluation run with the
    ``configs/gates/headroom.yaml`` config.

Inputs:
    A YAML config: ``scenario_config``, ``scenarios``, ``budgets_seconds``,
    ``solver_seeds``, ``actions`` (names), ``epochs``, ``workers``.

Outputs:
    ``results.csv``, ``noise.csv``, ``orders.csv`` and ``gates.md``.

Example:
    rail-recovery gates --config configs/gates/dev.yaml --output results/gates
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from rail_recovery.core.actions import Action
from rail_recovery.core.episode import EpisodeConfig, run_episode
from rail_recovery.core.policies.base import FixedController
from rail_recovery.experiments.common.parallel import run_jobs
from rail_recovery.experiments.common.run_info import write_run_info
from rail_recovery.experiments.common.scenarios import ScenarioSet, load_scenario, session_factory


def fixed_job(
    scenarios: ScenarioSet, name: str, index: int, budget: float, seed: int
) -> dict[str, Any] | None:
    """Final delay of one fixed action on one scenario, budget and seed."""
    scenario_seed, scenario = load_scenario(scenarios, index)
    if scenario is None:
        return None
    action = Action.parse(name)
    result = run_episode(
        session_factory(scenario, seed), FixedController(action), EpisodeConfig(budget, 1, seed)
    )
    return {
        "action": name,
        "group_size": action.group_size,
        "replan_order": action.order.value,
        "scenario_seed": scenario_seed,
        "time_budget_seconds": budget,
        "solver_seed": seed,
        "final_delay": result.final_delay,
    }


def noise_table(results: pd.DataFrame) -> pd.DataFrame:
    """Mean across scenarios of the per-scenario seed SD, per action and budget."""
    per = results.groupby(["action", "time_budget_seconds", "scenario_seed"])["final_delay"]
    sd = per.std(ddof=1).rename("seed_sd").reset_index()
    return sd.groupby(["action", "time_budget_seconds"])["seed_sd"].mean().reset_index()


def order_table(results: pd.DataFrame, noise: pd.DataFrame) -> pd.DataFrame:
    """Spread of mean delay across orders per size and budget, against the noise floor."""
    means = results.groupby(["group_size", "replan_order", "time_budget_seconds"])[
        "final_delay"
    ].mean()
    spread = means.groupby(["group_size", "time_budget_seconds"]).agg(lambda s: s.max() - s.min())
    floor = noise.groupby("time_budget_seconds")["seed_sd"].mean()
    table = spread.rename("order_spread").reset_index()
    table["noise_floor"] = table["time_budget_seconds"].map(floor)
    table["order_matters"] = table["order_spread"] > table["noise_floor"]
    return table


def run_gates(data: dict[str, Any], base_dir: Path, output: Path) -> str:
    """Run Gates 0 and 1 and write the outputs; returns the verdict text."""
    scenarios = ScenarioSet.from_mapping(data["scenario_config"], data["scenarios"], base_dir)
    jobs = [
        (scenarios, name, index, float(budget), int(seed))
        for name in data["actions"]
        for index in range(scenarios.count)
        for budget in data["budgets_seconds"]
        for seed in data.get("solver_seeds", [0, 1, 2])
    ]
    rows = [r for r in run_jobs(fixed_job, jobs, int(data.get("workers", 1))) if r]
    results = pd.DataFrame(rows)
    output.mkdir(parents=True, exist_ok=True)
    results.to_csv(output / "results.csv", index=False)
    noise = noise_table(results)
    noise.to_csv(output / "noise.csv", index=False)
    orders = order_table(results, noise)
    orders.to_csv(output / "orders.csv", index=False)
    keep = bool(orders["order_matters"].any()) and results["replan_order"].nunique() > 1
    verdict = (
        "# Gates 0 and 1\n\n"
        f"Noise floor (mean per-scenario seed SD) by budget:\n\n{noise.to_string(index=False)}\n\n"
        f"Order spread against the noise floor:\n\n{orders.to_string(index=False)}\n\n"
        f"Verdict: replanning order {'JOINS' if keep else 'does not join'} the action space.\n"
    )
    (output / "gates.md").write_text(verdict, encoding="utf-8")
    return verdict


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Options of the gates command."""
    parser.add_argument("--config", type=Path, required=True, help="gate config YAML")
    parser.add_argument("--output", type=Path, required=True, help="output directory")


def run(args: argparse.Namespace) -> int:
    """Run the gates from parsed arguments."""
    started = time.perf_counter()
    data = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    print(run_gates(data, args.config.parent, args.output))
    noise = pd.read_csv(args.output / "noise.csv")
    metrics = {
        f"noise_floor.{b:g}s": sd
        for b, sd in noise.groupby("time_budget_seconds")["seed_sd"].mean().items()
    }
    write_run_info(args.output, data, time.perf_counter() - started, stage="gates", metrics=metrics)
    return 0

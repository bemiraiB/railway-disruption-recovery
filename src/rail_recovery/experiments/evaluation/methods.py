"""Build every evaluated method as a controller, and run one evaluation job.

Purpose:
    Map method names to controllers so the runner treats them all alike:
    ``best_fixed`` (budget table), ``schedule``, ``bandit`` and
    ``bandit_warm`` (sweep priors), ``learned``, and ``fixed:<action>``
    (the per-action grid the hindsight oracle is computed from). The
    ``teacher`` job walks the episode with the rollout teacher instead.

Inputs:
    An :class:`EvaluationConfig`, a method name, a scenario slot, a budget
    and a solver seed.

Outputs:
    One result row (a dict) per job, or ``None`` if the slot has no
    disruption.

Example:
    >>> row = evaluation_job(config, "learned", index=0, budget=1.0, seed=0)
    >>> row["final_delay"] <= row["initial_delay"]
    True
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.episode import EpisodeConfig, run_episode
from rail_recovery.core.model.artifact import load_model
from rail_recovery.core.policies.bandit import ThompsonBanditController
from rail_recovery.core.policies.base import BudgetTableController, Controller, FixedController
from rail_recovery.core.policies.budget_table import BudgetTable
from rail_recovery.core.policies.learned import LearnedController
from rail_recovery.core.policies.schedule import ScheduleController
from rail_recovery.experiments.common.scenarios import load_scenario, session_factory
from rail_recovery.experiments.evaluation.config import EvaluationConfig
from rail_recovery.experiments.labels.walk import walk_episode

FIXED_PREFIX = "fixed:"


def _catalogue(config: EvaluationConfig) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(config.actions_file.read_text(encoding="utf-8"))
    return data


def action_space(config: EvaluationConfig) -> ActionSpace:
    """The action space of the training sweep."""
    return ActionSpace.from_names(_catalogue(config)["actions"])


def build_controller(config: EvaluationConfig, method: str) -> Controller:
    """Controller for ``method``."""
    table = BudgetTable.load(config.budget_table)
    if method.startswith(FIXED_PREFIX):
        return FixedController(Action.parse(method[len(FIXED_PREFIX) :]))
    if method == "best_fixed":
        return BudgetTableController(table)
    if method == "schedule" and config.schedule is not None:
        return ScheduleController.load(config.schedule)
    if method in ("bandit", "bandit_warm"):
        priors = _catalogue(config).get("prior_rewards") if method == "bandit_warm" else None
        bandit = ThompsonBanditController(action_space(config), priors, name=method)
        bandit.epochs = config.bandit_epochs
        return bandit
    if method == "learned" and config.model_dir is not None:
        return LearnedController(load_model(config.model_dir), table)
    raise ValueError(f"Cannot build method {method!r}")


def evaluation_job(
    config: EvaluationConfig, method: str, index: int, budget: float, seed: int
) -> dict[str, Any] | None:
    """Run one method on one scenario, budget and solver seed."""
    scenario_seed, scenario = load_scenario(config.scenarios, index)
    if scenario is None:
        return None
    make = session_factory(scenario, seed)
    row: dict[str, Any] = {
        "method": method,
        "scenario_seed": scenario_seed,
        "time_budget_seconds": budget,
        "solver_seed": seed,
    }
    if method == "teacher":
        table = BudgetTable.load(config.budget_table)
        walk = walk_episode(
            make,
            action_space(config),
            table.action_for(budget),
            budget_seconds=budget,
            epochs=config.epochs,
            continuation_seeds=config.teacher.continuation_seeds,
            rng=np.random.default_rng([seed, index]),
            follow_probability=1.0,
        )
        row.update(initial_delay=walk.initial_delay, final_delay=float(walk.final_delay))
        row.update(controller_seconds=float("nan"), fallbacks=0)
        return row
    result = run_episode(
        make, build_controller(config, method), EpisodeConfig(budget, config.epochs, seed)
    )
    row.update(
        initial_delay=result.initial_delay,
        final_delay=result.final_delay,
        controller_seconds=result.controller_seconds,
        fallbacks=result.fallbacks,
        actions=" ".join(d.action for d in result.decisions if d.ran),
    )
    return row

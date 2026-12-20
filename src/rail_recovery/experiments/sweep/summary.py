"""Summaries of a fixed-policy sweep: statistics and the per-budget winners.

Purpose:
    Aggregate the per-run results table into mean, spread and median delay per
    (group size, replanning order, budget), and pick the best fixed action per
    budget as a :class:`BudgetTable`.

Inputs:
    The ``results.csv`` table of a sweep, as a DataFrame.

Outputs:
    The ``summary.csv`` DataFrame, a :class:`BudgetTable` (saved as
    ``budget_table.json``) and the ``actions.json`` catalogue.

Example:
    >>> summary = summarise(results)
    >>> table = best_fixed_per_budget(summary)
    >>> table.action_for(5.0).name
    'g16-random'
"""

from __future__ import annotations

import pandas as pd

from rail_recovery.core.actions import Action
from rail_recovery.core.domain import ReplanOrder
from rail_recovery.core.policies.budget_table import BudgetEntry, BudgetTable

GROUP_COLUMNS = ["group_size", "replan_order", "time_budget_seconds"]


def summarise(results: pd.DataFrame) -> pd.DataFrame:
    """Mean, standard deviation, standard error and median per setting and budget."""
    grouped = results.groupby(GROUP_COLUMNS)
    summary = grouped.agg(
        scenarios=("scenario_index", "nunique"),
        mean_initial_delay=("initial_delay", "mean"),
        mean_total_delay=("total_delay", "mean"),
        std_total_delay=("total_delay", "std"),
        sem_total_delay=("total_delay", "sem"),
        median_total_delay=("total_delay", "median"),
        mean_delay_reduction=("delay_reduction", "mean"),
    )
    return summary.reset_index()


def best_fixed_per_budget(summary: pd.DataFrame, neighbourhood: str = "delay_based") -> BudgetTable:
    """Lowest mean delay per budget; ties go to the smaller group size."""
    entries = []
    for budget_value, rows in summary.groupby("time_budget_seconds"):
        budget = float(budget_value)  # type: ignore[arg-type]
        ranked = rows.sort_values(["mean_total_delay", "group_size", "replan_order"])
        best = ranked.iloc[0]
        action = Action(int(best["group_size"])).with_order(str(best["replan_order"]))
        entries.append(BudgetEntry(budget, action.name, float(best["mean_total_delay"])))
    return BudgetTable(tuple(entries), neighbourhood)


def action_catalogue(results: pd.DataFrame, table: BudgetTable) -> dict[str, object]:
    """Contents of ``actions.json``: the action space, base actions and bandit priors.

    The prior of each action is its mean share of initial delay removed per
    second at the smallest budget, used by the warm-started bandit.
    """
    names = [
        Action(int(size), ReplanOrder(order)).name
        for size, order in results[["group_size", "replan_order"]]
        .drop_duplicates()
        .sort_values(["group_size", "replan_order"])
        .itertuples(index=False)
    ]
    smallest = results["time_budget_seconds"].min()
    rows = results[results["time_budget_seconds"] == smallest]
    priors = {
        Action(int(size), ReplanOrder(order)).name: float(
            group["delay_reduction"].mean() / smallest
        )
        for (size, order), group in rows.groupby(["group_size", "replan_order"])
    }
    return {
        "actions": names,
        "base_by_budget": {f"{entry.budget_seconds:g}": entry.action for entry in table.entries},
        "prior_rewards": priors,
    }

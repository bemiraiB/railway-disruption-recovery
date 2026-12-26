"""Compare the methods and apply the pass rule written before the runs.

Purpose:
    Average each method over solver seeds, compare it per scenario with the
    better MAPF-LNS group size, and report bootstrap intervals and the verdict.

Inputs:
    ``runs.csv`` from :mod:`rail_recovery.experiments.pricing.runner`.

Outputs:
    ``summary.csv`` (mean delay left per method), ``comparisons.csv`` (method
    against rival) and a verdict dictionary.

Example:
    >>> verdict = analyse(Path("results/pricing/runs.csv"), Path("results/pricing"))
    >>> verdict["goal_400_trains"]
    True
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

NEW_METHOD = "arp_trains"
TIME_LIMIT_SECONDS = 10.5
RESAMPLES = 10_000


def _scores(runs: pd.DataFrame, method: str, trains: int, seconds: float) -> pd.Series:
    chosen = runs[(runs["method"] == method) & (runs["trains"] == trains)]
    return chosen.groupby("scenario_seed")[f"delay_{seconds:g}s"].mean()


def best_rival(runs: pd.DataFrame, trains: int, seconds: float) -> str:
    """The MAPF-LNS group size with the lower mean delay at ``seconds``."""
    rivals = sorted(name for name in runs["method"].unique() if name.startswith("lns_"))
    return str(min(rivals, key=lambda name: float(_scores(runs, name, trains, seconds).mean())))


def compare(
    runs: pd.DataFrame, trains: int, method: str, seconds: float, rival_seconds: float
) -> dict[str, object]:
    """Relative delay of ``method`` against the best rival, with a 95 % interval."""
    rival = best_rival(runs, trains, rival_seconds)
    ours = _scores(runs, method, trains, seconds)
    theirs = _scores(runs, rival, trains, rival_seconds)
    if not ours.index.equals(theirs.index):
        raise ValueError(f"{method} and {rival} ran on different scenarios")
    ratios = np.log(ours.to_numpy(float) / theirs.to_numpy(float))
    rng = np.random.default_rng(0)
    means = ratios[rng.integers(0, len(ratios), (RESAMPLES, len(ratios)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {
        "trains": trains,
        "method": method,
        "seconds": seconds,
        "rival": rival,
        "rival_seconds": rival_seconds,
        "scenarios": len(ratios),
        "wins": int((ratios < 0).sum()),
        "change_percent": 100 * (np.exp(ratios.mean()) - 1),
        "low_percent": 100 * (np.exp(low) - 1),
        "high_percent": 100 * (np.exp(high) - 1),
    }


def summarise(runs: pd.DataFrame) -> pd.DataFrame:
    """Mean delay and mean share of the first plan's delay left, per method and time."""
    rows = []
    checkpoints = [c for c in runs.columns if c.startswith("delay_") and c.endswith("s")]
    for (trains, method), group in runs.groupby(["trains", "method"]):
        for column in checkpoints:
            values = group[[column, "initial_delay", "scenario_seed"]].dropna()
            if values.empty:
                continue
            share = values[column] / values["initial_delay"]
            rows.append(
                {
                    "trains": trains,
                    "method": method,
                    "seconds": float(column[len("delay_") : -1]),
                    "mean_delay": values.groupby("scenario_seed")[column].mean().mean(),
                    "share_left": share.groupby(values["scenario_seed"]).mean().mean(),
                }
            )
    return pd.DataFrame(rows)


def analyse(runs_path: Path, output: Path) -> dict[str, bool]:
    """Write the tables and return the verdict of each deciding rule."""
    runs = pd.read_csv(runs_path)
    summarise(runs).to_csv(output / "summary.csv", index=False)
    rows = []
    for trains in sorted(runs["trains"].unique()):
        rows.append(compare(runs, trains, NEW_METHOD, 10, 30))
        for method in sorted(set(runs["method"])):
            budget = runs.loc[runs["method"] == method, "budget"].min()
            if not method.startswith("lns_") and budget >= 10:
                rows.append(compare(runs, trains, method, 10, 10))
        rows.append(compare(runs, trains, f"{NEW_METHOD}_30s", 30, 30))
    table = pd.DataFrame(rows)
    table.to_csv(output / "comparisons.csv", index=False)
    goal = table[
        (table["trains"] == 400) & (table["method"] == NEW_METHOD) & (table["rival_seconds"] == 30)
    ]
    ours = runs[runs["method"] == NEW_METHOD]
    return {
        "goal_400_trains": bool(len(goal) == 1 and goal["high_percent"].iloc[0] <= 0),
        "every_plan_valid": bool(runs["plan_error"].fillna("").eq("").all()),
        "on_time": bool((ours["seconds"] <= TIME_LIMIT_SECONDS).all()),
    }

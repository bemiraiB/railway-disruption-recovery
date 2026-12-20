"""Figures for budget sweeps.

Purpose:
    Draw the sweep figure: mean delay against budget per group size, and mean anytime
    curves.

Inputs:
    The ``results.csv`` and ``anytime_curves.csv`` tables of one replanning order.

Outputs:
    A PNG file; the function returns its path.

Example:
    >>> plot_sweep(results, curves, "results/smoke/sweep.png")
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from numpy.typing import NDArray

# Ordered blue ramp: larger repair groups are darker. Steps chosen so the
# lightest line still has 2:1 contrast on white.
_ORDINAL_BLUES = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"]
_TEXT = "#0b0b0b"
_TEXT_SECONDARY = "#5c5c5c"
_GRID = "#e7e7e7"
_AXIS = "#c2c2c2"


def _colours(count: int) -> list[str]:
    if count <= len(_ORDINAL_BLUES):
        start = max(0, (len(_ORDINAL_BLUES) - count) // 2)
        return _ORDINAL_BLUES[start : start + count]
    positions = np.linspace(0, len(_ORDINAL_BLUES) - 1, count)
    return [_ORDINAL_BLUES[int(round(p))] for p in positions]


def _style_axes(axes: Any) -> None:
    axes.set_facecolor("white")
    axes.grid(True, which="major", color=_GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axes.spines[side].set_color(_AXIS)
    axes.tick_params(colors=_TEXT_SECONDARY, labelsize=9)
    axes.xaxis.label.set_color(_TEXT)
    axes.yaxis.label.set_color(_TEXT)


def mean_anytime_curves(
    curves: pd.DataFrame, results: pd.DataFrame, times: NDArray[Any]
) -> pd.DataFrame:
    """Average remaining-delay fraction over scenarios on a common time grid.

    For each run, the incumbent's delay at every time in ``times`` is divided by
    the run's initial delay; runs with no initial delay are left out.
    """
    initial = results.groupby(["scenario_index", "group_size"])["initial_delay"].first()
    rows = []
    for (scenario, group_size), run in curves.groupby(["scenario_index", "group_size"]):
        start = initial.get((scenario, group_size), 0)
        if not start or start <= 0:
            continue
        run = run.sort_values("elapsed_seconds")
        index = np.searchsorted(run["elapsed_seconds"].to_numpy(), times, side="right") - 1
        delays = run["total_delay"].to_numpy()
        values = np.where(index >= 0, delays[np.clip(index, 0, None)] / start, np.nan)
        rows.append(pd.DataFrame({"group_size": group_size, "time": times, "fraction": values}))
    if not rows:
        return pd.DataFrame(columns=["group_size", "time", "fraction"])
    grouped = pd.concat(rows).groupby(["group_size", "time"])["fraction"].mean()
    return grouped.reset_index()


def plot_sweep(results: pd.DataFrame, curves: pd.DataFrame, path: str | Path) -> Path:
    """Draw the sweep figure and save it to ``path``.

    Left: mean total delay against time budget, one line per repair-group size
    (error bars: standard error over scenarios).
    Right: mean anytime curve, as the fraction of the initial delay remaining.
    """
    path = Path(path)
    group_sizes = sorted(results["group_size"].unique())
    colours = dict(zip(group_sizes, _colours(len(group_sizes)), strict=True))
    budgets = sorted(results["time_budget_seconds"].unique())

    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
    figure.patch.set_facecolor("white")

    summary = (
        results.groupby(["group_size", "time_budget_seconds"])["total_delay"]
        .agg(["mean", "sem"])
        .reset_index()
    )
    for group_size in group_sizes:
        rows = summary[summary["group_size"] == group_size]
        left.errorbar(
            rows["time_budget_seconds"],
            rows["mean"],
            yerr=rows["sem"].fillna(0),
            color=colours[group_size],
            linewidth=2,
            marker="o",
            markersize=5,
            markeredgecolor="white",
            markeredgewidth=1,
            capsize=0,
            elinewidth=1,
            label=f"group size {group_size}",
        )
    initial_mean = results.groupby("scenario_index")["initial_delay"].first().mean()
    left.set_xscale("log")
    left.set_xticks(budgets)
    left.set_xticklabels([f"{b:g}" for b in budgets])
    left.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    left.set_xlabel("Time budget (s)")
    left.set_ylabel("Mean total delay (train-steps)")
    left.set_title(
        f"Delay after the budget (delay propagation alone: {initial_mean:.0f})",
        loc="left",
        fontsize=11,
        color=_TEXT,
    )
    left.set_ylim(bottom=0)
    _style_axes(left)
    left_legend = left.legend(frameon=False, fontsize=8, loc="lower left")
    for text in left_legend.get_texts():
        text.set_color(_TEXT)

    low = max(1e-3, min(curves["elapsed_seconds"].min(), budgets[0]) if len(curves) else 1e-3)
    times = np.geomspace(low, max(budgets), 200)
    mean_curves = mean_anytime_curves(curves, results, times)
    for group_size in group_sizes:
        rows = mean_curves[mean_curves["group_size"] == group_size]
        right.plot(
            rows["time"],
            rows["fraction"],
            color=colours[group_size],
            linewidth=2,
            label=f"group size {group_size}",
        )
    right.set_xscale("log")
    right.set_xlabel("Computation time (s)")
    right.set_ylabel("Fraction of initial delay remaining")
    right.set_title("Mean anytime curve", loc="left", fontsize=11, color=_TEXT)
    right.set_ylim(0, 1.05)
    _style_axes(right)
    legend = right.legend(frameon=False, fontsize=8, loc="lower left")
    for text in legend.get_texts():
        text.set_color(_TEXT)

    scenarios = results["scenario_index"].nunique()
    figure.suptitle(
        f"Fixed-policy MAPF-LNS repair over {scenarios} disruption scenarios",
        x=0.01,
        ha="left",
        fontsize=12,
        color=_TEXT,
    )
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, facecolor="white")
    plt.close(figure)
    return path

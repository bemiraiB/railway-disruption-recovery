"""Draw the evaluation figure: mean delay left per method across budgets.

Purpose:
    One picture of the main result: every method's mean final delay at each
    budget on a log-scaled budget axis, with the best fixed setting drawn as
    the reference line.

Inputs:
    The evaluation ``summary.csv`` table (method, budget, mean, std, count).

Outputs:
    A PNG file; the function returns its path.

Example:
    >>> plot_evaluation(summary, Path("results/evaluation/evaluation.png"))
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402


def plot_evaluation(summary: pd.DataFrame, path: Path) -> Path:
    """Plot mean delay against budget, one line per method."""
    figure, axis = plt.subplots(figsize=(7, 4.5))
    for method, group in summary.groupby("method"):
        group = group.sort_values("time_budget_seconds")
        reference = method == "best_fixed"
        axis.plot(
            group["time_budget_seconds"],
            group["mean"],
            marker="o",
            label=str(method),
            color="black" if reference else None,
            linewidth=2.5 if reference else 1.5,
        )
    axis.set_xscale("log")
    axis.set_xlabel("time budget (s)")
    axis.set_ylabel("mean delay left at the budget (train-steps)")
    axis.set_title("Held-out evaluation")
    axis.grid(True, which="both", alpha=0.3)
    axis.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path

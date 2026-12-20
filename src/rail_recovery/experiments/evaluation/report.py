"""Write the evaluation report: tables, the primary verdict and a figure.

Purpose:
    Turn the raw evaluation rows into what a reader needs: mean delay per
    method and budget, every method's gain over the best fixed setting with
    bootstrap bounds and Holm-corrected p-values, the pre-registered primary
    endpoint and non-inferiority checks, and a plain-language verdict.

Inputs:
    The evaluation results DataFrame and the output directory.

Outputs:
    ``summary.csv``, ``comparisons.csv``, ``report.md`` and
    ``evaluation.png``; returns the report text.

Example:
    >>> text = write_report(results, Path("results/evaluation"))
    >>> "Primary endpoint" in text
    True
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from rail_recovery.experiments.evaluation.methods import FIXED_PREFIX
from rail_recovery.experiments.evaluation.stats import (
    per_scenario,
    pooled_gain,
    relative_gains,
    wilcoxon_by_budget,
    with_oracle,
)

REFERENCE = "best_fixed"
#: Budgets below this many seconds are "short" (the primary endpoint pools them).
LONG_BUDGET_SECONDS = 30.0
NON_INFERIORITY_MARGIN = -0.01


def _markdown(frame: pd.DataFrame) -> str:
    header = "| " + " | ".join(frame.columns) + " |"
    rule = "|" + "---|" * len(frame.columns)
    body = [
        "| " + " | ".join(f"{v:.4g}" if isinstance(v, float) else str(v) for v in row) + " |"
        for row in frame.itertuples(index=False)
    ]
    return "\n".join([header, rule, *body])


def write_report(results: pd.DataFrame, output: Path) -> str:
    """Write all report files into ``output`` and return the Markdown text."""
    scenarios = with_oracle(per_scenario(results))
    shown = scenarios[~scenarios["method"].str.startswith(FIXED_PREFIX)]
    summary = (
        shown.groupby(["method", "time_budget_seconds"])["final_delay"]
        .agg(mean="mean", std="std", count="count")
        .reset_index()
    )
    summary.to_csv(output / "summary.csv", index=False)
    table = summary.pivot(index="method", columns="time_budget_seconds", values="mean")

    budgets = [float(budget) for budget in table.columns]
    comparisons = []
    lines = ["# Evaluation report", "", "## Mean delay left at the budget", ""]
    lines += [_markdown(table.reset_index().rename(columns=str)), ""]
    lines += ["The teacher runs on a subset of scenarios; compare it through the paired gains.", ""]
    lines += ["## Gain over the best fixed setting", ""]
    for method in sorted(set(shown["method"]) - {REFERENCE}):
        tests = wilcoxon_by_budget(scenarios, method, REFERENCE).assign(method=method)
        comparisons.append(tests)
        gains = relative_gains(scenarios, method, REFERENCE)
        primary = pooled_gain(gains, [b for b in budgets if b < LONG_BUDGET_SECONDS])
        long = pooled_gain(gains, [b for b in budgets if b >= LONG_BUDGET_SECONDS])
        verdict = "beats" if primary[1] > 0 else "does not clearly beat"
        lines.append(
            f"- **{method}** {verdict} the best fixed setting at short budgets: mean gain "
            f"{primary[0]:.2%}, 95 % lower bound {primary[1]:.2%} ({primary[2]} scenarios)."
        )
        if long[2]:
            ok = "non-inferior" if long[1] > NON_INFERIORITY_MARGIN else "possibly worse"
            lines.append(
                f"  At long budgets it is {ok}: mean gain {long[0]:.2%}, bound {long[1]:.2%}."
            )
    if comparisons:
        merged = pd.concat(comparisons, ignore_index=True)
        merged.to_csv(output / "comparisons.csv", index=False)
        lines += ["", "## Per-budget tests (Wilcoxon, Holm-corrected)", "", _markdown(merged)]
    lines += [
        "",
        "Primary endpoint: per-scenario gain of `learned` over `best_fixed`, pooled over the",
        f"budgets below {LONG_BUDGET_SECONDS:g} s; it holds if the 95 % lower bound is above 0.",
    ]
    text = "\n".join(lines) + "\n"
    (output / "report.md").write_text(text, encoding="utf-8")

    from rail_recovery.experiments.reporting.evaluation_plot import plot_evaluation

    plot_evaluation(summary, output / "evaluation.png")
    return text

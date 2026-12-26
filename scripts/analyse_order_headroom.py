"""Pre-registered analysis of the order + size headroom check (200 and 400 trains).

An arm is one (replan order, group size) setting; otherwise as in analyse_large_headroom.py.

Purpose:
    For each train count and budget, use solver seeds 0-1 to pick (a) the best
    fixed group size over all scenarios and (b) the best size per scenario, then
    score both on seeds 2-3; swap the halves and average the two per-scenario
    gains. Gain = (fixed - per-scenario pick) / fixed. Report the mean gain with a
    95% percentile bootstrap interval over scenarios (10,000 resamples).
    PASS for a train count: gain >= 1.5% at BOTH 15 s and 30 s, and the one-sided
    bootstrap test of gain > 0 at both budgets (p = larger of the two) survives a
    Holm correction over the 3 train counts at one-sided alpha 0.025 (the level of
    a 95% two-sided interval). The run passes if at least one train count passes.
    Also reports wins per size and mean delay per size and budget.

Inputs:
    ``--input``: folder with ``full_runs.csv``.

Outputs:
    ``full_analysis.md`` and ``full_analysis_*.csv`` in the same folder.

Example:
    python scripts/analyse_large_headroom.py --input results/headroom_large
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

BUDGETS = [5, 15, 30]
GATE_BUDGETS = [15, 30]
HALVES = ([0, 1], [2, 3])
RESAMPLES = 10_000
MIN_GAIN, ALPHA = 0.015, 0.025


def split_gain(runs: pd.DataFrame, col: str) -> pd.DataFrame:
    """Per-scenario gain of the per-scenario pick over the best fixed size, cross-fitted."""
    per = []
    for fit, test in (HALVES, HALVES[::-1]):
        a = runs[runs["solver_seed"].isin(fit)]
        b = runs[runs["solver_seed"].isin(test)]
        fixed = a.groupby("group_size")[col].mean().idxmin()
        pick = a.groupby(["scenario_seed", "group_size"])[col].mean().unstack().idxmin(axis=1)
        tb = b.groupby(["scenario_seed", "group_size"])[col].mean().unstack()
        ref = tb[fixed]
        cand = pd.Series([tb.loc[s, pick[s]] for s in tb.index], index=tb.index)
        per.append(
            pd.DataFrame(
                {
                    "fixed": ref,
                    "pick": cand,
                    "fixed_size": fixed,
                    "gain": (ref - cand) / ref.clip(lower=1),
                }
            )
        )
    return pd.concat(per, keys=[0, 1]).reset_index(level=0, names=["half", "scenario_seed"])


def bootstrap(values: np.ndarray, seed: int = 0) -> tuple[float, float, float, float]:
    rng = np.random.default_rng(seed)
    means = values[rng.integers(0, len(values), (RESAMPLES, len(values)))].mean(axis=1)
    return (
        float(values.mean()),
        float(np.percentile(means, 2.5)),
        float(np.percentile(means, 97.5)),
        float((means <= 0).mean()),
    )


def holm(pvalues: dict[int, float], alpha: float) -> dict[int, bool]:
    order = sorted(pvalues, key=pvalues.get)
    reject, still = {}, True
    for i, k in enumerate(order):
        still = still and pvalues[k] <= alpha / (len(order) - i)
        reject[k] = still
    return reject


def to_md(frame: pd.DataFrame) -> str:
    cols = list(frame.columns)
    rows = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in frame.itertuples(index=False):
        rows.append(
            "| " + " | ".join(f"{v:.4f}" if isinstance(v, float) else str(v) for v in r) + " |"
        )
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, required=True)
    folder = parser.parse_args().input
    runs = pd.read_csv(folder / "full_runs.csv")
    runs["arm"] = runs["replan_order"] + "/" + runs["group_size"].astype(str)
    runs["group_size"] = runs["arm"]  # an arm is one (order, size) setting
    gains, wins, means = [], [], []
    for trains, t in runs.groupby("trains"):
        for b in BUDGETS:
            col = f"delay_{b}s"
            g = split_gain(t, col)
            per_scenario = g.groupby("scenario_seed")["gain"].mean().to_numpy()
            mean, low, high, p = bootstrap(per_scenario)
            fixed_sizes = "/".join(str(s) for s in g.groupby("half")["fixed_size"].first())
            gains.append(
                {
                    "trains": trains,
                    "budget_s": b,
                    "scenarios": len(per_scenario),
                    "fixed_size_per_half": fixed_sizes,
                    "mean_gain": mean,
                    "ci_low": low,
                    "ci_high": high,
                    "p_one_sided": p,
                    "gain_of_totals": 1 - g["pick"].sum() / g["fixed"].sum(),
                }
            )
            table = t.pivot_table(
                index=["scenario_seed", "solver_seed"], columns="group_size", values=col
            )
            best = table.eq(table.min(axis=1), axis=0)
            share = best.div(best.sum(axis=1), axis=0).mean()
            sm = table.groupby(level=0).mean()
            sbest = sm.eq(sm.min(axis=1), axis=0)
            sshare = sbest.div(sbest.sum(axis=1), axis=0).mean()
            for size in table.columns:
                wins.append(
                    {
                        "trains": trains,
                        "budget_s": b,
                        "group_size": size,
                        "win_share_runs": share[size],
                        "win_share_scenarios": sshare[size],
                    }
                )
                sub = t[t["group_size"] == size]
                means.append(
                    {
                        "trains": trains,
                        "budget_s": b,
                        "group_size": size,
                        "mean_delay": table[size].mean(),
                        "share_of_initial_left": (sub[col] / sub["initial_delay"]).mean(),
                    }
                )
    gains_df = pd.DataFrame(gains)
    verdict, pvals = [], {}
    for trains, g in gains_df.groupby("trains"):
        gate = g[g["budget_s"].isin(GATE_BUDGETS)]
        pvals[trains] = float(gate["p_one_sided"].max())
        verdict.append(
            {
                "trains": trains,
                "min_gain_15_30": float(gate["mean_gain"].min()),
                "min_ci_low_15_30": float(gate["ci_low"].min()),
                "p_max": pvals[trains],
            }
        )
    rejected = holm(pvals, ALPHA)
    verdict_df = pd.DataFrame(verdict)
    verdict_df["holm_significant"] = verdict_df["trains"].map(rejected)
    verdict_df["passes"] = (verdict_df["min_gain_15_30"] >= MIN_GAIN) & verdict_df[
        "holm_significant"
    ]
    overall = "PASS" if verdict_df["passes"].any() else "FAIL"
    sections = {
        "gain": gains_df,
        "verdict": verdict_df,
        "wins": pd.DataFrame(wins),
        "mean_delay": pd.DataFrame(means),
    }
    text = [f"# Order + size headroom: {overall}", ""]
    for name, frame in sections.items():
        frame.to_csv(folder / f"full_analysis_{name}.csv", index=False)
        text += [f"## {name}", "", to_md(frame), ""]
    (folder / "full_analysis.md").write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main()

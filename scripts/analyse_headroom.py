"""Pre-registered analysis of the headroom check v0.2 (seed sweep, bound, portfolio).

Purpose:
    1. Honest headroom: leave-one-seed-out choice of group size per scenario and
       budget, scored on the held-out seed against size 16.
    2. Gap of size 16 to the lower bound.
    3. Equal-CPU portfolio: best of k simultaneous size-16 runs at T against one
       size-16 run at k x T.
    4. How often each size wins, and the seed-to-seed spread of size 16.
    Relative gain is (reference - candidate) / reference per scenario, averaged
    over scenarios, with a 95% percentile bootstrap interval over scenarios
    (10,000 resamples). A reference of 0 is replaced by 1 in the denominator.

Inputs:
    ``--input``: folder with ``sweep/results.csv``, ``lower_bound.csv`` and
    ``portfolio_runs.csv`` (any missing part is skipped).

Outputs:
    ``analysis_*.csv`` tables and ``analysis.md`` in the same folder.

Example:
    python scripts/analyse_headroom.py --input results/headroom_v02
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

REF = 16
RESAMPLES = 10_000
PASS_GAIN = 0.015


def bootstrap(values: np.ndarray, seed: int = 0) -> tuple[float, float, float]:
    """Mean and 95% percentile bootstrap interval over the given per-scenario values."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(RESAMPLES, len(values)))
    means = values[idx].mean(axis=1)
    return float(values.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def rel_gain(ref: np.ndarray | pd.Series, cand: np.ndarray | pd.Series) -> np.ndarray:
    ref, cand = np.asarray(ref, float), np.asarray(cand, float)
    return (ref - cand) / np.maximum(ref, 1.0)


def gain_row(label: dict[str, object], ref: pd.Series, cand: pd.Series) -> dict[str, object]:
    mean, low, high = bootstrap(rel_gain(ref, cand))
    total = 1.0 - cand.sum() / ref.sum()
    return {
        **label,
        "scenarios": len(ref),
        "mean_rel_gain": mean,
        "ci_low": low,
        "ci_high": high,
        "gain_of_totals": total,
    }


def honest_headroom(res: pd.DataFrame) -> pd.DataFrame:
    """Leave-one-seed-out size choice (ties go to size 16, then the smaller size)."""
    seeds = sorted(res["solver_seed"].unique())
    rows = []
    for budget, by_budget in res.groupby("time_budget_seconds"):
        table = by_budget.pivot_table(
            index=["scenario_index", "solver_seed"], columns="group_size", values="total_delay"
        )
        sizes = sorted(table.columns, key=lambda g: (g != REF, g))
        per_scenario = []
        for scenario, block in table.groupby(level=0):
            block = block.droplevel(0)
            gains = []
            for held in seeds:
                train = block.drop(index=held).mean()
                pick = min(sizes, key=lambda g: (train[g], sizes.index(g)))
                gains.append((block.loc[held, REF], block.loc[held, pick], pick))
            ref = np.array([g[0] for g in gains])
            cand = np.array([g[1] for g in gains])
            per_scenario.append(
                {
                    "scenario_index": scenario,
                    "ref": ref.mean(),
                    "cand": cand.mean(),
                    "gain": rel_gain(ref, cand).mean(),
                    "picks_not_16": sum(g[2] != REF for g in gains),
                }
            )
        frame = pd.DataFrame(per_scenario)
        mean, low, high = bootstrap(frame["gain"].to_numpy())
        rows.append(
            {
                "budget_s": budget,
                "scenarios": len(frame),
                "mean_rel_gain": mean,
                "ci_low": low,
                "ci_high": high,
                "gain_of_totals": 1 - frame["cand"].sum() / frame["ref"].sum(),
                "share_folds_not_16": frame["picks_not_16"].sum() / (5 * len(frame)),
            }
        )
    out = pd.DataFrame(rows)
    out["passes_budget"] = (out["mean_rel_gain"] >= PASS_GAIN) & (out["ci_low"] > 0)
    return out


def oracle_headroom(res: pd.DataFrame) -> pd.DataFrame:
    """In-sample best size per scenario and seed (not honest; an upper bound)."""
    rows = []
    for budget, b in res.groupby("time_budget_seconds"):
        t = b.pivot_table(
            index=["scenario_index", "solver_seed"], columns="group_size", values="total_delay"
        )
        g = pd.Series(rel_gain(t[REF], t.min(axis=1)), index=t.index).groupby(level=0).mean()
        mean, low, high = bootstrap(g.to_numpy())
        rows.append(
            {"budget_s": budget, "oracle_mean_rel_gain": mean, "ci_low": low, "ci_high": high}
        )
    return pd.DataFrame(rows)


def wins_and_spread(res: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for budget, b in res.groupby("time_budget_seconds"):
        t = b.pivot_table(
            index=["scenario_index", "solver_seed"], columns="group_size", values="total_delay"
        )
        best = t.eq(t.min(axis=1), axis=0)
        share = best.div(best.sum(axis=1), axis=0).mean()  # ties shared equally
        m = t.groupby(level=0).mean()
        mbest = m.eq(m.min(axis=1), axis=0)
        mshare = mbest.div(mbest.sum(axis=1), axis=0).mean()
        s16 = t[REF].groupby(level=0).agg(["mean", "std"])
        s16 = s16[s16["mean"] > 0]
        row: dict[str, object] = {"budget_s": budget}
        for g in t.columns:
            row[f"win_run_g{g}"] = share[g]
            row[f"win_scen_g{g}"] = mshare[g]
            row[f"mean_delay_g{g}"] = t[g].mean()
        row["g16_seed_rel_sd"] = float((s16["std"] / s16["mean"]).mean())
        rows.append(row)
    return pd.DataFrame(rows)


def bound_gap(res: pd.DataFrame, bound: pd.DataFrame) -> pd.DataFrame:
    g16 = res[res["group_size"] == REF].merge(bound, on="scenario_index")
    rows = []
    for budget, b in g16.groupby("time_budget_seconds"):
        lb, d = b["lower_bound"], b["total_delay"]
        ratio = d.mean() / lb.mean() if lb.mean() > 0 else float("inf")
        rows.append(
            {
                "budget_s": budget,
                "mean_g16": d.mean(),
                "mean_lb": lb.mean(),
                "ratio_g16_over_lb": ratio,
                "rel_gap_mean": float(((d - lb) / d.where(d > 0)).mean()),
                "share_within_2pct": float((d <= 1.02 * lb).mean()),
                "share_g16_zero": float((d == 0).mean()),
                "g16_per_active_train": float((d / b["active_trains"]).mean()),
                "g16_share_of_initial": float((d / b["initial_delay"]).mean()),
            }
        )
    return pd.DataFrame(rows)


def portfolio(res: pd.DataFrame, port: pd.DataFrame) -> pd.DataFrame:
    single = (
        res[res["group_size"] == REF]
        .groupby(["scenario_index", "time_budget_seconds"])["total_delay"]
        .mean()
    )
    rows = []
    for (k, budget), b in port.groupby(["k", "time_budget_seconds"]):
        best = b.groupby(["scenario_index", "replicate"])["total_delay"].min()
        p = best.groupby(level=0).mean()
        one_core_same_t = single.xs(budget, level=1).reindex(p.index)
        ref = single.xs(k * budget, level=1).reindex(p.index)
        rows.append(
            gain_row(
                {
                    "k": k,
                    "T_s": budget,
                    "single_budget_s": k * budget,
                    "mean_portfolio": p.mean(),
                    "mean_single_kT": ref.mean(),
                    "mean_single_T": one_core_same_t.mean(),
                },
                ref,
                p,
            )
        )
    return pd.DataFrame(rows)


def to_markdown(frame: pd.DataFrame) -> str:
    cols = list(frame.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in frame.itertuples(index=False):
        cells = [f"{v:.4f}" if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    folder = args.input
    res = pd.read_csv(folder / "sweep" / "results.csv")
    sections = {
        "1. Honest headroom (leave-one-seed-out vs size 16)": honest_headroom(res),
        "1b. In-sample oracle (not honest, context only)": oracle_headroom(res),
        "4. Wins per size and size-16 seed spread": wins_and_spread(res),
    }
    if (folder / "lower_bound.csv").exists():
        bound = pd.read_csv(folder / "lower_bound.csv")
        sections["2. Size 16 vs lower bound"] = bound_gap(res, bound)
    if (folder / "portfolio_runs.csv").exists():
        port = pd.read_csv(folder / "portfolio_runs.csv")
        sections["3. Equal-CPU portfolio (k cores at T vs 1 core at kT)"] = portfolio(res, port)
    text = []
    names = ["headroom", "oracle", "wins_spread", "lower_bound_gap", "portfolio"]
    for title, frame in sections.items():
        name = names[["1.", "1b", "4.", "2.", "3."].index(title[:2])]
        frame.to_csv(folder / f"analysis_{name}.csv", index=False)
        text += [f"## {title}", "", to_markdown(frame), ""]
    (folder / "analysis.md").write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main()

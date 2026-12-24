"""Compare the methods and apply the pass rule that was fixed before the test.

Purpose:
    Average the added lateness over solver seeds, compare safe-mix with every
    rival map by map, and answer the five rules with bootstrap intervals over
    the maps. Two measures are used:

    * ``typical``: the average ratio between two methods on the same map
      (geometric mean). Every map counts the same. Used for rules 3 and 4 and
      for the prices, where lateness is never zero.
    * ``total``: the ratio of the summed lateness. Used for rule 5, because
      after a small breakdown a map can end with no added lateness at all.

Inputs:
    ``runs.csv`` from :mod:`rail_recovery.experiments.recovery.runner`.

Outputs:
    ``summary.csv``, ``comparisons.csv`` and a verdict per rule.

Example:
    >>> verdict = analyse(Path("results/recovery/runs.csv"), Path("results/recovery"))
    >>> verdict["3 main rule"]
    True
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

OURS = "safe_mix"
RIVALS = ("lns", "lns2", "partial", "arp")
LONG_RIVAL = "lns_30s"
PRICED = "priced_mix"
MAIN_CASE = (400, "big")
TIME_LIMIT_SECONDS = 10.5
MAIN_LIMIT_PERCENT = -20.0
PRICES_LIMIT_PERCENT = -3.0
NOT_WORSE_PERCENT = 5.0
RESAMPLES = 10_000


def _late(runs: pd.DataFrame, case: tuple[int, str], method: str) -> pd.Series:
    trains, breakdown = case
    chosen = runs[
        (runs["trains"] == trains) & (runs["breakdown"] == breakdown) & (runs["method"] == method)
    ]
    return chosen.groupby("map_seed")["late"].mean()


def _percent(ratio: float) -> float:
    return 100 * (ratio - 1)


def compare(
    runs: pd.DataFrame, case: tuple[int, str], method: str, rival: str
) -> dict[str, object]:
    """Change in added lateness of ``method`` against ``rival``, with 95 % intervals."""
    ours, theirs = _late(runs, case, method), _late(runs, case, rival)
    if not ours.index.equals(theirs.index) or ours.empty:
        raise ValueError(f"{method} and {rival} did not run on the same maps in {case}")
    a, b = ours.to_numpy(float), theirs.to_numpy(float)
    draws = np.random.default_rng(0).integers(0, len(a), (RESAMPLES, len(a)))
    row: dict[str, object] = {
        "trains": case[0], "breakdown": case[1], "method": method, "rival": rival,
        "maps": len(a), "wins": int((a < b).sum()), "ties": int((a == b).sum()),
    }  # fmt: skip
    ratios = np.log(np.maximum(a, 1.0) / np.maximum(b, 1.0))
    low, high = np.percentile(ratios[draws].mean(axis=1), [2.5, 97.5])
    row["typical_percent"] = _percent(float(np.exp(ratios.mean())))
    row["typical_low"], row["typical_high"] = (_percent(float(np.exp(v))) for v in (low, high))
    low, high = np.percentile(a[draws].sum(axis=1) / b[draws].sum(axis=1), [2.5, 97.5])
    row["total_percent"] = _percent(float(a.sum() / b.sum()))
    row["total_low"], row["total_high"] = _percent(float(low)), _percent(float(high))
    return row


def summarise(runs: pd.DataFrame) -> pd.DataFrame:
    """Mean results per case and method; every map counts the same."""
    columns = ["late", "net", "broken_late", "knock_on", "late_trains", "first_plan_seconds",
               "complete", "adopted"]  # fmt: skip
    keys = ["trains", "breakdown", "method"]
    per_map = runs.groupby([*keys, "map_seed"])[columns].mean()
    summary = per_map.groupby(level=keys).mean()
    summary["maps"] = per_map.groupby(level=keys).size()
    return summary.reset_index()


def analyse(runs_path: Path, output: Path) -> dict[str, bool]:
    """Write the tables and return the verdict of every rule."""
    runs = pd.read_csv(runs_path)
    cases = [tuple(case) for case in runs[["trains", "breakdown"]].drop_duplicates().to_numpy()]
    methods = set(runs["method"])
    rows = [
        compare(runs, case, OURS, rival)
        for case in cases
        for rival in (*RIVALS, LONG_RIVAL)
        if rival in methods
    ]
    if PRICED in methods:
        rows += [compare(runs, case, PRICED, OURS) for case in cases]
    table = pd.DataFrame(rows)
    output.mkdir(parents=True, exist_ok=True)
    summarise(runs).to_csv(output / "summary.csv", index=False)
    table.to_csv(output / "comparisons.csv", index=False)

    is_main = (table["trains"] == MAIN_CASE[0]) & (table["breakdown"] == MAIN_CASE[1])
    ours = table["method"] == OURS
    main = table[is_main & ours & table["rival"].isin(RIVALS)]
    long = table[is_main & ours & (table["rival"] == LONG_RIVAL)]
    others = table[~is_main & ours & table["rival"].isin(RIVALS)]
    short_runs = runs[runs["budget"] <= 10]
    first = pd.to_numeric(runs.loc[runs["method"] == OURS, "first_plan_seconds"])
    verdict = {
        "1 valid and on time": bool(
            runs["plan_error"].fillna("").eq("").all()
            and (short_runs["seconds"] <= TIME_LIMIT_SECONDS).all()
        ),
        "2 first plan within 1 s": bool((first <= 1.0).mean() >= 0.99),
        "3 main rule": bool(
            set(main["rival"]) == set(RIVALS)
            and (main["typical_percent"] <= MAIN_LIMIT_PERCENT).all()
            and (main["typical_high"] < 0).all()
        ),
        "4 beats 30 s MAPF-LNS": bool(len(long) == 1 and (long["typical_high"] < 0).all()),
        "5 never clearly worse": bool(
            len(others) > 0 and (others["total_high"] <= NOT_WORSE_PERCENT).all()
        ),
    }
    prices = table[is_main & (table["method"] == PRICED)]
    verdict["prices stay in"] = bool(
        len(prices) == 1
        and (prices["typical_percent"] <= PRICES_LIMIT_PERCENT).all()
        and (prices["typical_high"] < 0).all()
    )
    return verdict

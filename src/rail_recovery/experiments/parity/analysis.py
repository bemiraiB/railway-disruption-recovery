"""Compare our engine with the reference MAPF-LNS program from a parity run.

Purpose:
    Turn ``runs.csv`` and ``curves.csv`` into the numbers that decide parity:
    final sum of delays (cost minus the sum of shortest distances), the
    delay at fixed times and fixed iteration counts, the area under the delay
    curve, iterations per second, the seed-to-seed spread of each engine, and
    a paired bootstrap interval of the relative difference per map. The main
    parity test is iteration-matched (same number of LNS iterations for every
    run of a map), so a faster implementation cannot pass for a better
    algorithm; the delay at the end of the time budget is reported as well.

Inputs:
    A parity output folder with ``runs.csv`` and ``curves.csv``; the time
    budget; an equivalence margin (relative, e.g. 0.05 for 5%).

Outputs:
    ``summary.csv``, ``checkpoints.csv``, ``parity.png`` and ``summary.md``
    in the same folder; returns the summary table.

Example:
    >>> summary = analyse_parity(Path("results/parity/paper_maps"), budget=60.0)
"""

from __future__ import annotations

import csv
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from numpy.typing import NDArray  # noqa: E402

Key = tuple[str, str, int, int, int]  # engine, map, agents, scenario, seed
KEYS = ("engine", "map_name", "num_agents", "scenario", "seed")
ENGINES = ("reference", "ours")
TIME_POINTS = (1.0, 5.0, 10.0, 30.0, 60.0)
ITERATION_POINTS = (100, 1000, 10000)


@dataclass(frozen=True)
class Run:
    """One run: its row in runs.csv and its improvement curve."""

    key: Key
    initial_cost: int
    final_cost: int
    lower_bound: int
    iterations: int
    seconds: NDArray[np.float64]
    iteration: NDArray[np.float64]
    cost: NDArray[np.float64]

    def at(self, column: str, point: float) -> float:
        """Delay of the incumbent at a time or iteration; NaN before the first plan."""
        axis = self.seconds if column == "seconds" else self.iteration
        index = int(np.searchsorted(axis, point, side="right")) - 1
        return float(self.cost[index]) - self.lower_bound if index >= 0 else float("nan")

    def auc(self, budget: float) -> float:
        """Area under the delay-over-time curve from the first plan to the budget, per second."""
        ends = np.minimum(np.append(self.seconds[1:], budget), budget)
        widths = np.maximum(0.0, ends - self.seconds)
        return float(np.sum((self.cost - self.lower_bound) * widths)) / budget


def _key(row: dict[str, str]) -> Key:
    return (row["engine"], row["map_name"], int(row["num_agents"]), int(row["scenario"]),
            int(row["seed"]))  # fmt: skip


def load_runs(folder: Path) -> list[Run]:
    """Finished runs of a parity folder, with their curves sorted by time."""
    points: dict[Key, list[tuple[float, float, float]]] = defaultdict(list)
    with (folder / "curves.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            points[_key(row)].append(
                (float(row["seconds"]), float(row["iteration"]), float(row["cost"]))
            )
    runs = []
    with (folder / "runs.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("success", "1") == "0":
                continue  # no plan found: counted by the paper comparison, not here
            curve = np.array(sorted(points[_key(row)]), dtype=np.float64)
            runs.append(Run(_key(row), int(row["initial_cost"]), int(row["final_cost"]),
                            int(row["sum_of_distances"]), int(row["iterations"]),
                            curve[:, 0], curve[:, 1], curve[:, 2]))  # fmt: skip
    return runs


def _instances(runs: Sequence[Run]) -> list[tuple[str, int]]:
    return sorted({(run.key[1], run.key[2]) for run in runs})


def checkpoints(runs: Sequence[Run], budget: float) -> list[dict[str, object]]:
    """Delay of every run at fixed times and iterations, matched iterations and AUC.

    The iteration-matched delay judges every run of a map after the same number of
    iterations (the fewest any run of that map reached), which removes speed differences.
    """
    matched = {
        instance: min(r.iterations for r in runs if (r.key[1], r.key[2]) == instance)
        for instance in _instances(runs)
    }
    rows: list[dict[str, object]] = []
    for run in runs:
        row: dict[str, object] = dict(zip(KEYS, run.key, strict=True))
        for t in TIME_POINTS:
            row[f"delay_t{t:g}"] = run.at("seconds", t)
        for n in ITERATION_POINTS:
            row[f"delay_i{n}"] = run.at("iteration", n) if run.iterations >= n else float("nan")
        n_matched = matched[(run.key[1], run.key[2])]
        row["matched_iterations"] = n_matched
        row["delay_matched"] = run.at("iteration", n_matched)
        row["final_delay"] = run.final_cost - run.lower_bound
        row["initial_delay"] = run.initial_cost - run.lower_bound
        row["auc"] = run.auc(budget)
        row["iterations"] = run.iterations
        rows.append(row)
    return rows


def _relative(ours: dict[int, list[float]], ref: dict[int, list[float]]) -> NDArray[np.float64]:
    """Per scenario solved by both: (ours - reference) / reference; 0 when both are 0."""
    out = []
    for s in sorted(set(ours) & set(ref)):
        o, r = float(np.mean(ours[s])), float(np.mean(ref[s]))
        if r > 0:
            out.append((o - r) / r)
        elif o == 0:
            out.append(0.0)
    return np.array(out, dtype=np.float64)


def _bootstrap_ci(values: NDArray[np.float64], rng: np.random.Generator) -> tuple[float, float]:
    means = rng.choice(values, size=(10000, len(values)), replace=True).mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def _verdict(low: float, high: float, margin: float) -> str:
    if -margin <= low and high <= margin:
        return "match"
    if high < 0:
        return "ours lower"
    return "ours higher" if low > 0 else "inconclusive"


def summarise(
    points: Sequence[dict[str, object]], margin: float, budget: float
) -> list[dict[str, object]]:
    """Per map: both engines' means and spreads and the paired relative difference."""

    def values(engine: str, name: str, agents: int, metric: str) -> dict[int, list[float]]:
        by_scenario: dict[int, list[float]] = defaultdict(list)
        for p in points:
            if (p["engine"], p["map_name"], p["num_agents"]) == (engine, name, agents):
                by_scenario[int(str(p["scenario"]))].append(float(str(p[metric])))
        return by_scenario

    rng = np.random.default_rng(0)
    rows: list[dict[str, object]] = []
    pooled: dict[str, list[float]] = defaultdict(list)
    instances = sorted({(str(p["map_name"]), int(str(p["num_agents"]))) for p in points})
    for name, agents in instances:
        row: dict[str, object] = {"map": name, "agents": agents}
        row["matched_iterations"] = next(
            int(str(p["matched_iterations"]))
            for p in points
            if (p["map_name"], p["num_agents"]) == (name, agents)
        )
        for engine in ENGINES:
            for metric in ("delay_matched", "final_delay", "auc", "initial_delay"):
                flat = [v for vs in values(engine, name, agents, metric).values() for v in vs]
                row[f"{engine}_{metric}"] = float(np.mean(flat))
            iterations = values(engine, name, agents, "iterations").values()
            row[f"{engine}_iter_per_s"] = (
                float(np.mean([v for vs in iterations for v in vs])) / budget
            )
            # Seed-to-seed spread: standard deviation within a scenario, relative to its mean.
            for metric in ("delay_matched", "final_delay"):
                groups = values(engine, name, agents, metric).values()
                cvs = [np.std(g, ddof=1) / np.mean(g) for g in groups if len(g) > 1]
                row[f"{engine}_{metric}_seed_cv"] = float(np.mean(cvs)) if cvs else float("nan")
        for metric in ("delay_matched", "final_delay", "auc"):
            ours = values("ours", name, agents, metric)
            ref = values("reference", name, agents, metric)
            relative = _relative(ours, ref)
            low, high = _bootstrap_ci(relative, rng) if len(relative) else (np.nan, np.nan)
            row[f"{metric}_rel_diff"] = float(relative.mean())
            row[f"{metric}_ci_low"], row[f"{metric}_ci_high"] = low, high
            if metric != "auc":
                row[f"{metric}_verdict"] = _verdict(low, high, margin)
            pooled[metric].extend(relative.tolist())
        rows.append(row)
    # Every instance of every map together: the overall parity test.
    row = {"map": "all", "agents": 0}
    for metric, relative_list in pooled.items():
        relative = np.array(relative_list, dtype=np.float64)
        low, high = _bootstrap_ci(relative, rng)
        row[f"{metric}_rel_diff"] = float(relative.mean())
        row[f"{metric}_ci_low"], row[f"{metric}_ci_high"] = low, high
        if metric != "auc":
            row[f"{metric}_verdict"] = _verdict(low, high, margin)
    rows.append(row)
    return rows


def plot(runs: Sequence[Run], path: Path, budget: float) -> None:
    """Median delay over time and over iterations, both engines, one row per map."""
    instances = _instances(runs)
    fig, axes = plt.subplots(len(instances), 2, figsize=(11, 3.2 * len(instances)), squeeze=False)
    grid_t = np.geomspace(0.05, budget, 200)
    colours = {"reference": "#1f77b4", "ours": "#d62728"}
    for r, (name, agents) in enumerate(instances):
        for engine in ENGINES:
            mine = [run for run in runs if run.key[:3] == (engine, name, agents)]
            if not mine:
                continue  # this engine found no plan on any instance of the row
            last = max(min(run.iterations for run in mine), 2)
            grid_i = np.unique(np.geomspace(1, last, 150).astype(int))
            for axis, column, grid in ((axes[r, 0], "seconds", grid_t),
                                       (axes[r, 1], "iteration", grid_i)):  # fmt: skip
                data = np.array([[run.at(column, float(x)) for x in grid] for run in mine])
                axis.plot(grid, np.nanmedian(data, axis=0), color=colours[engine], label=engine)
                axis.fill_between(grid, np.nanquantile(data, 0.25, axis=0),
                                  np.nanquantile(data, 0.75, axis=0),
                                  color=colours[engine], alpha=0.2)  # fmt: skip
        axes[r, 0].set(xscale="log", xlabel="seconds", ylabel="sum of delays",
                       title=f"{name}, {agents} agents: over time")  # fmt: skip
        axes[r, 1].set(xscale="log", xlabel="iteration", title="over iterations")
        axes[r, 0].legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def analyse_parity(folder: Path, budget: float, margin: float = 0.05) -> pd.DataFrame:
    """Write summary.csv, checkpoints.csv and parity.png; return the summary."""
    runs = load_runs(folder)
    points = checkpoints(runs, budget)
    summary = pd.DataFrame(summarise(points, margin, budget))
    pd.DataFrame(points).drop(columns=["iterations"]).to_csv(
        folder / "checkpoints.csv", index=False
    )
    summary.to_csv(folder / "summary.csv", index=False)
    plot(runs, folder / "parity.png", budget)
    return summary

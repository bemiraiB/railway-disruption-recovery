"""Set parity runs side by side with the published numbers of the MAPF-LNS paper.

Purpose:
    Li et al. (IJCAI 2021), Table 4, report for each map and number of agents
    the average sum of delays of the first and final (60 s) solution over the
    25 "random" scenarios, and an upper bound on suboptimality (final sum of
    costs divided by the sum of shortest-path distances). This module computes
    the same three numbers from ``runs.csv`` for each engine and puts them next
    to the published ones.

Inputs:
    ``runs.csv`` from :func:`rail_recovery.experiments.parity.runner.run_parity`
    and the ``paper`` entries of the parity config's map rows.

Outputs:
    A table (``paper_comparison.csv``): one row per map and number of agents.

Example:
    >>> table = compare_with_paper(Path("results/parity/table4"), config_rows)
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any

FIELDS = [
    "map",
    "agents",
    "group_size",
    "reference_init",
    "instances",
    "reference_solved",
    "ours_solved",
    "paper_initial_delay",
    "reference_initial_delay",
    "ours_initial_delay",
    "paper_final_delay",
    "reference_final_delay",
    "ours_final_delay",
    "paper_subopt",
    "reference_subopt",
    "ours_subopt",
]


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def compare_with_paper(folder: Path, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Average first/final delay and suboptimality per engine next to the paper's values.

    ``rows`` are the config's map rows that have a ``paper`` entry with
    ``initial``, ``final`` and ``subopt``. Delay = sum of costs - sum of distances.
    """
    sums: dict[tuple[str, str, int], dict[str, list[float]]] = defaultdict(
        lambda: defaultdict(list)
    )
    with (folder / "runs.csv").open(encoding="utf-8") as handle:
        for r in csv.DictReader(handle):
            key = (r["engine"], r["map_name"], int(r["num_agents"]))
            sums[key]["runs"].append(1)
            if r.get("success", "1") == "0":
                continue
            distances = int(r["sum_of_distances"])
            sums[key]["initial"].append(int(r["initial_cost"]) - distances)
            sums[key]["final"].append(int(r["final_cost"]) - distances)
            sums[key]["subopt"].append(int(r["final_cost"]) / distances)
    table = []
    for row in rows:
        paper = row.get("paper")
        if not paper:
            continue
        name, agents = str(row["map"]), int(row["agents"])
        out: dict[str, Any] = {
            "map": name,
            "agents": agents,
            "group_size": row.get("group_size"),
            "reference_init": row.get("reference_init"),
            "instances": len(sums[("ours", name, agents)]["runs"]),
            "paper_initial_delay": paper["initial"],
            "paper_final_delay": paper["final"],
            "paper_subopt": paper["subopt"],
        }
        for engine in ("reference", "ours"):
            values = sums[(engine, name, agents)]
            out[f"{engine}_solved"] = len(values["final"])
            out[f"{engine}_initial_delay"] = round(_mean(values["initial"]), 1)
            out[f"{engine}_final_delay"] = round(_mean(values["final"]), 1)
            out[f"{engine}_subopt"] = round(_mean(values["subopt"]), 3)
        table.append(out)
    with (folder / "paper_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(table)
    return table

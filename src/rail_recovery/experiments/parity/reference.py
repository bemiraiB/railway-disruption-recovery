"""Call the reference MAPF-LNS program (a local build) and read what it writes.

Purpose:
    Run the authors' program on one MovingAI instance for a whole anytime run
    (first plan, then LNS until the time limit), or get only its first plan from
    the optional ``_mapf_lns`` module (their solver code, linked into our
    package), which our engine then continues from.

Inputs:
    The executable, the map and scenario files, the number of agents, the time
    limit, the neighbourhood size, the first-plan solver (PP, PPS or EECBS) and
    a seed (read through ``LNS_SEED`` by our local seed patch).

Outputs:
    The per-iteration statistics rows, or the first plan as one cell list per
    agent with the seconds it took.

Example:
    >>> plan, seconds = first_plan(map_path, scen, 300, 60.0, "EECBS", seed=0)
"""

from __future__ import annotations

import csv
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def _run(
    binary: Path, map_path: Path, scen: Path, agents: int, budget: float, args: list[str],
    seed: int,
) -> list[dict[str, str]]:  # fmt: skip
    with tempfile.TemporaryDirectory() as tmp:
        stats = Path(tmp) / "stats.csv"
        command = [str(binary), "-m", str(map_path), "-a", str(scen), "-k", str(agents),
                   "-t", str(budget), *args, "--stats", str(stats)]  # fmt: skip
        env = dict(os.environ, LNS_SEED=str(seed))
        # Its first-plan solvers do not always stop at the limit; a run that overshoots
        # this much found no plan in time.
        subprocess.run(command, check=True, capture_output=True, env=env, timeout=2 * budget + 30)
        with stats.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
    if not rows or int(rows[0]["sum of costs"]) < 0:
        raise RuntimeError("reference program found no plan")
    if float(rows[0]["runtime"]) > budget:
        raise RuntimeError("first plan not found within the time limit")
    return rows


def anytime_run(
    binary: Path, map_path: Path, scen: Path, agents: int, budget: float, group_size: int,
    init: str, seed: int,
) -> list[dict[str, str]]:  # fmt: skip
    """Statistics rows of a whole run: the row's first-plan solver, then PP repairs."""
    args = ["--neighborSize", str(group_size), "--initAlgo", init,
            "--replanAlgo", "PP", "--destoryStrategy", "Adaptive"]  # fmt: skip
    return _run(binary, map_path, scen, agents, budget, args, seed)


def first_plan(
    map_path: Path, scen: Path, agents: int, budget: float, init: str, seed: int,
) -> tuple[list[list[int]], float]:  # fmt: skip
    """The original code's first plan (cell ids row * width + col) and the seconds it took.

    Uses the optional ``_mapf_lns`` module, which builds their EECBS, PPS and PP solvers
    unchanged from the submodule (``-Ccmake.define.RAIL_WITH_MAPF_LNS=ON``), in a child
    process, because those solvers can end their process on an internal error.
    """
    if importlib.util.find_spec("rail_recovery._mapf_lns") is None:
        raise RuntimeError(
            "the original first-plan solvers are not built; reinstall with "
            "-Ccmake.define.RAIL_WITH_MAPF_LNS=ON"
        )
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "plan.json"
        command = [sys.executable, "-m", "rail_recovery.experiments.parity.first_plan_worker",
                   str(map_path), str(scen), str(agents), init, str(budget), str(seed),
                   str(out)]  # fmt: skip
        done = subprocess.run(command, capture_output=True, text=True, timeout=2 * budget + 30)
        if done.returncode == 2:
            raise RuntimeError(f"original {init} found no first plan within the time limit")
        if done.returncode != 0:
            last = (done.stdout.strip().splitlines() or ["no output"])[-1]
            raise RuntimeError(f"original {init} stopped with an error: {last}")
        plan = json.loads(out.read_text(encoding="utf-8"))
    return [list(p) for p in plan["paths"]], float(plan["seconds"])


def short_error(error: Exception) -> str:
    """One line for the results file, without the command line (it holds local paths)."""
    if isinstance(error, subprocess.TimeoutExpired):
        return f"timed out after {error.timeout:.0f} s without a plan"
    if isinstance(error, subprocess.CalledProcessError):
        return f"program exited with code {error.returncode}"
    text = str(error)
    return text.splitlines()[0][:200] if text else type(error).__name__

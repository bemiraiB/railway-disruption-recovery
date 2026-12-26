"""Run one first plan of the original MAPF-LNS code in its own process.

Purpose:
    The original solvers stop the whole process on some internal errors (their
    PPS calls ``exit(1)`` when its swap bookkeeping breaks) and print to the
    console. Running each first plan in a short-lived child process keeps such
    a failure to one recorded run instead of ending the experiment.

Inputs:
    Command-line arguments: map, scenario, agents, algorithm, time limit, seed
    and the JSON file to write.

Outputs:
    The JSON file with "paths" and "seconds"; exit code 0 on success, 2 when no
    plan was found, anything else when the solver crashed.

Example:
    python -m rail_recovery.experiments.parity.first_plan_worker
        (args: m.map s.scen 300 EECBS 60 0 out.json)
"""

from __future__ import annotations

import json
import sys


def main(argv: list[str]) -> int:
    """Build the plan named by ``argv`` and write it; return the exit code."""
    from rail_recovery import _mapf_lns  # type: ignore[attr-defined]

    map_path, scen, agents, algorithm, limit, seed, out = argv
    try:
        plan = _mapf_lns.first_plan(map_path, scen, int(agents), algorithm, float(limit), int(seed))
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 2
    with open(out, "w", encoding="utf-8") as handle:
        json.dump({"paths": plan["paths"], "seconds": plan["seconds"]}, handle)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Check a plan against a DISPLIB case, independently of the solver.

Purpose:
    Let the solver's tests run without DISPLIB's own program, which has to be
    downloaded separately. The rules were written from the DISPLIB format
    description and share no code with the solver.

Inputs:
    Two paths: the case and the plan, both DISPLIB JSON. Only the ``op_delay``
    objective is supported: ``coeff`` for each second after ``threshold``.

Outputs:
    ``solution is feasible`` and the objective value, or the first rule that
    the plan breaks. The wording follows DISPLIB's program, so either can be
    given to the tests as ``DISPLIB_CHECKER``.

Example:
    python plan_checker.py case.json plan.json
"""

from __future__ import annotations

import collections
import json
import pathlib
import sys
from typing import Any


def check(case: dict[str, Any], plan: dict[str, Any]) -> str | None:
    """Return the first broken rule, or None when the plan is valid."""
    events = collections.defaultdict(list)
    for event in plan["events"]:
        events[event["train"]].append((event["operation"], event["time"]))
    use = collections.defaultdict(list)
    for train, operations in enumerate(case["trains"]):
        path = events.get(train, [])
        if not path or path[0][0] != 0 or operations[path[-1][0]]["successors"]:
            return f"train {train}: route not complete"
        for (here, start), (after, end) in zip(path, path[1:], strict=False):
            operation = operations[here]
            if after not in operation["successors"]:
                return f"train {train}: {here} to {after} is not allowed"
            if end < start + operation["min_duration"]:
                return f"train {train}: too fast at {here}"
            for held in operation.get("resources", []):
                free = end + held.get("release_time", 0)
                use[held["resource"]].append((start, free, train))
        for index, start in path:
            if start < operations[index].get("start_lb", 0):
                return f"train {train}: too early at {index}"
    for track, stays in use.items():
        stays.sort()
        for (_, free, first), (start, _, second) in zip(stays, stays[1:], strict=False):
            if start < free and first != second:
                return f"{track}: trains {first} and {second} together"
    score = 0
    for part in case["objective"]:
        reached = dict(events[part["train"]])[part["operation"]]
        score += part.get("coeff", 1) * max(0, reached - part["threshold"])
    if score != plan["objective_value"]:
        return f"the score is {score}, not {plan['objective_value']}"
    return None


def main() -> int:
    """Check one plan and print the verdict."""
    case, plan = (json.loads(pathlib.Path(name).read_text()) for name in sys.argv[1:3])
    broken = check(case, plan)
    if broken:
        print(broken)
        return 1
    print(f"solution is feasible\nobjective value {plan['objective_value']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

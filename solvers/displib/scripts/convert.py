"""Convert DISPLIB JSON cases to the text format read by cpp/problem.cpp.

Usage: python -I convert.py OUT_DIR CASE.json ...
Only cases where every operation uses at most one track with release time 0, and
where the score is seconds late at the exit, are accepted; others raise an error.
"""

import json
import pathlib
import sys


def convert(source: pathlib.Path, target: pathlib.Path) -> None:
    case = json.loads(source.read_text())
    due = {}
    for part in case["objective"]:
        last = len(case["trains"][part["train"]]) - 1
        ok = part["operation"] == last and part.get("coeff", 0) == 1 and not part.get("increment", 0)
        if not ok or part["train"] in due:
            raise ValueError(f"{source.name}: unsupported score")
        due[part["train"]] = part.get("threshold", 0)
    tracks: dict[str, int] = {}
    lines = []
    for number, train in enumerate(case["trains"]):
        lines.append(f"{len(train)} {due[number]}")
        for index, op in enumerate(train):
            held = op.get("resources", [])
            if len(held) > 1 or any(r.get("release_time", 0) for r in held):
                raise ValueError(f"{source.name}: unsupported track use")
            if "start_ub" in op and index > 0:
                raise ValueError(f"{source.name}: unsupported latest start")
            track = tracks.setdefault(held[0]["resource"], len(tracks)) if held else -1
            after = op["successors"]
            lines.append(" ".join(map(str, [op.get("start_lb", 0), op["min_duration"], track, len(after), *after])))
    target.write_text(f"{len(case['trains'])} {len(tracks)}\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    for name in sys.argv[2:]:
        path = pathlib.Path(name)
        convert(path, pathlib.Path(sys.argv[1]) / f"{path.stem}.txt")

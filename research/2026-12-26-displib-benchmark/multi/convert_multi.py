"""Convert DISPLIB JSON cases to the text format read by the solver for several tracks per step.

Usage: python -I convert_multi.py OUT_DIR CASE.json ...
"""
import json
import pathlib
import sys

for name in sys.argv[2:]:
    source = pathlib.Path(name)
    case = json.loads(source.read_text())
    parts = {}
    for part in case["objective"]:
        assert part["type"] == "op_delay" and (part["train"], part["operation"]) not in parts
        parts[part["train"], part["operation"]] = (part.get("coeff", 0), part.get("threshold", 0), part.get("increment", 0))
    tracks: dict[str, int] = {}
    lines = []
    for number, train in enumerate(case["trains"]):
        lines.append(str(len(train)))
        for index, op in enumerate(train):
            if "start_ub" in op and (index > 0 or op["start_ub"] != op.get("start_lb", 0)):
                raise ValueError(f"{source.name}: unsupported latest start")
            holds = {}
            for held in op.get("resources", []):
                track = tracks.setdefault(held["resource"], len(tracks))
                holds[track] = max(holds.get(track, 0), held.get("release_time", 0))
            row = [op.get("start_lb", 0), op.get("min_duration", 0), *parts.get((number, index), (0, 0, 0)),
                   len(holds), *(v for pair in holds.items() for v in pair), len(op["successors"]), *op["successors"]]
            lines.append(" ".join(map(str, row)))
    (pathlib.Path(sys.argv[1]) / f"{source.stem}.txt").write_text(f"{len(case['trains'])} {len(tracks)}\n" + "\n".join(lines) + "\n")

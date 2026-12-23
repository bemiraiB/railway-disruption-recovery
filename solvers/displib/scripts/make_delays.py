"""Make fresh disturbances: the public nor5 timetables with newly drawn late trains.

Usage: python -I make_delays.py OUT_DIR SEED CASE.json ...
Every tenth train on average may leave 5 to 60 minutes later than in the source case.
All other data stay as they are, so a valid plan always exists.
"""
import json, pathlib, random, sys

out, seed = pathlib.Path(sys.argv[1]), int(sys.argv[2])
for name in map(pathlib.Path, sys.argv[3:]):
    case = json.loads(name.read_text())
    rng = random.Random(f"{seed}/{name.stem}")
    for train in case["trains"]:
        if rng.random() < 0.1:
            wait = rng.randint(300, 3600)
            for k in train[0]["successors"]:
                train[k]["start_lb"] = train[k].get("start_lb", 0) + wait
    (out / f"{name.stem.replace('nor5', 'fresh')}.json").write_text(json.dumps(case))

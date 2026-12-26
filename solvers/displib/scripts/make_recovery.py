"""Turn a public case and a good plan for it into a recovery case: the plan is the running timetable,
new delays hit some trains, and only lateness against the timetable counts.

Usage: python -I make_recovery.py OUT_DIR SEED PLAN_DIR CASE.json ...
PLAN_DIR holds CASE.json plans. Every tenth train on average may leave 5 to 60 minutes later than in the timetable.
Writes OUT_DIR/CASE_SEED.json (a DISPLIB case) and OUT_DIR/CASE_SEED.order (train, operation and time of every event).
Trains do not leave earlier than in the timetable, and the plan before the delays is known to everybody.
"""
import json, pathlib, random, sys

out, seed, plans = pathlib.Path(sys.argv[1]), int(sys.argv[2]), pathlib.Path(sys.argv[3])
for name in map(pathlib.Path, sys.argv[4:]):
    case = json.loads(name.read_text())
    events = json.loads((plans / name.name).read_text())["events"]
    rng = random.Random(f"recovery/{seed}/{name.stem}")
    times = [{} for _ in case["trains"]]
    for e in events:
        times[e["train"]][e["operation"]] = e["time"]
    for number, train in enumerate(case["trains"]):
        first = train[0]["successors"]
        planned = min(times[number][k] for k in first if k in times[number])
        wait = rng.randint(300, 3600) if rng.random() < 0.1 else 0
        for k in first:
            train[k]["start_lb"] = max(train[k].get("start_lb", 0), planned + wait)
    for part in case["objective"]:
        part["threshold"] = times[part["train"]][part["operation"]]
    (out / f"{name.stem}_{seed}.json").write_text(json.dumps(case))
    (out / f"{name.stem}_{seed}.order").write_text("".join(f"{e['train']} {e['operation']} {e['time']}\n" for e in events))

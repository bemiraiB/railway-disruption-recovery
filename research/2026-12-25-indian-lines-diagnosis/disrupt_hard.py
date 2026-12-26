"""Usage: disrupt.py OUT SEED KIND LINE ...   KIND: day (real entry delays) or breakdown (the same day plus broken-down trains).
Real delays: one real date per problem from a year of public running history (53 trains, 11 Dec 2025 - 10 Dec 2026).
Each train draws a delay seen at the station where it enters (or the nearest one on the line with data) within 7 days of that
date; a train that is itself in the history uses its own delay on that date. Goods trains: ASSUMED the same delays.
breakdown: 3 trains stand still for 60 minutes in the middle of the line (ASSUMED)."""
import json, pathlib, random, sqlite3, sys, datetime
W = pathlib.Path("/tmp/w")
NEW = {"MGS": "DDU", "ALD": "PRYJ", "JHS": "VGLJ", "NYN": "NYN"}
db = sqlite3.connect(f"file:{W}/src/railpulse/railpulse-main/data/train_eta.db?mode=ro", uri=True)
def main(out, seed, kind, lines):
    out.mkdir(parents=True, exist_ok=True)
    for name in lines:
        case = json.load(open(W / f"cases/{name}.json")); info = json.load(open(W / f"cases/{name}.info"))["trains"]
        plan = json.load(open(W / f"timetable/{name}.plan"))["events"]
        codes = [r[0] for r in json.load(open(W / "data/tracks.json"))[name]]
        rng = random.Random(f"india/{seed}/{name}")
        day = datetime.date(2025, 12, 20) + datetime.timedelta(rng.randrange(345))
        lo, hi = str(day - datetime.timedelta(7)), str(day + datetime.timedelta(7))
        def pool(start):
            order = codes if start == codes[0] else codes[::-1]
            for c in order:
                v = [x for x, in db.execute("select delay_min from delays where station=? and delay_min is not null and run_date between ? and ? order by train_no,run_date", (NEW.get(c, c), lo, hi))]
                if len(v) >= 10: return c, v
            raise SystemExit(f"no delays for {name}")
        pools = {s: pool(s) for s in {t["entry_station"] for t in info}}
        times = [{} for _ in case["trains"]]
        for e in plan: times[e["train"]][e["operation"]] = e["time"]
        waits = []
        for n, (ops, t) in enumerate(zip(case["trains"], info)):
            where, values = pools[t["entry_station"]]
            own = db.execute("select delay_min from delays where delay_min is not null and train_no=? and station=? and run_date=?", (t["number"], NEW.get(where, where), str(day))).fetchone()
            wait = 60 * max(0, own[0] if own else rng.choice(values)); waits.append(wait)
            first = ops[0]["successors"]
            planned = min(times[n][k] for k in first if k in times[n])
            for k in first: ops[k]["start_lb"] = planned + wait
        for o in case["objective"]: o["threshold"] = times[o["train"]][o["operation"]]
        if kind == "breakdown":
            for n in rng.sample(range(len(info)), min(12, len(info) // 3)):
                ops = case["trains"][n]; on = sorted(times[n])
                mid = [o for o in on if len(on) // 4 < on.index(o) < 3 * len(on) // 4 and "loop" not in ops[o].get("resources", [{"resource": ""}])[0]["resource"] and "main" not in ops[o].get("resources", [{"resource": ""}])[0]["resource"]]
                ops[rng.choice(mid or on[1:-1])]["min_duration"] += 7200
        stem = f"{name}_{kind}_{seed}"
        (out / f"{stem}.json").write_text(json.dumps(case))
        (out / f"{stem}.order").write_text("".join(f"{e['train']} {e['operation']} {e['time']}\n" for e in plan))
        late = sorted(w // 60 for w in waits)
        print(stem, day, "delay station", {k: v[0] for k, v in pools.items()}, "late trains", sum(w > 0 for w in waits), "of", len(waits), "median", late[len(late) // 2], "p90", late[int(.9 * len(late))])
main(pathlib.Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4:])

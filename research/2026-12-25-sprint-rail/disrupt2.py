"""Usage: disrupt2.py CASES TIMETABLES OUT SEED BROKEN MINUTES NAME ...   Real entry delays plus broken-down trains, for lines and networks.
As disrupt.py, but the delay station is the nearest one (in km) with at least 10 records within 7 days of the drawn date."""
import json, math, pathlib, pickle, random, sqlite3, sys, datetime
db = sqlite3.connect("file:/tmp/w/src/railpulse/railpulse-main/data/train_eta.db?mode=ro", uri=True)
NEW = {"MGS": "DDU", "ALD": "PRYJ", "JHS": "VGLJ"}
ST = pickle.load(open("/tmp/w/data/tt.pkl", "rb"))[1]
have = {s for s, in db.execute("select distinct station from delays")}
old = {v: k for k, v in NEW.items()}
where = {s: ST.get(old.get(s, s), (0, None))[1] for s in have}; where = {s: p for s, p in where.items() if p}
cases, tables, out, seed, broken, minutes = *map(pathlib.Path, sys.argv[1:4]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
out.mkdir(parents=True, exist_ok=True)
def dist(a, b): return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1])
for name in sys.argv[7:]:
    case = json.load(open(cases / f"{name}.json")); info = json.load(open(cases / f"{name}.info"))["trains"]
    plan = json.load(open(tables / f"{name}.plan"))["events"]
    rng = random.Random(f"india2/{seed}/{name}"); day = datetime.date(2025, 12, 20) + datetime.timedelta(rng.randrange(345))
    lo, hi = str(day - datetime.timedelta(7)), str(day + datetime.timedelta(7)); pools = {}
    for s in sorted({t["entry_station"] for t in info}):
        for c in sorted(where, key=lambda c: dist(where[c], ST[s][1])):
            v = [x for x, in db.execute("select delay_min from delays where station=? and delay_min is not null and run_date between ? and ? order by train_no,run_date", (c, lo, hi))]
            if len(v) >= 10: pools[s] = (c, v); break
    times = [{} for _ in case["trains"]]
    for e in plan: times[e["train"]][e["operation"]] = e["time"]
    for n, (ops, t) in enumerate(zip(case["trains"], info)):
        c, v = pools[t["entry_station"]]
        own = db.execute("select delay_min from delays where delay_min is not null and train_no=? and station=? and run_date=?", (t["number"], c, str(day))).fetchone()
        wait = 60 * max(0, own[0] if own else rng.choice(v)); first = ops[0]["successors"]
        planned = min(times[n][k] for k in first if k in times[n])
        for k in first: ops[k]["start_lb"] = planned + wait
    for o in case["objective"]: o["threshold"] = times[o["train"]][o["operation"]]
    for n in rng.sample(range(len(info)), min(broken, len(info) // 3)):
        ops = case["trains"][n]; on = sorted(times[n])
        open_line = [o for o in on[len(on) // 4:3 * len(on) // 4 + 1] if "-" in ops[o].get("resources", [{"resource": ""}])[0]["resource"]]
        ops[rng.choice(open_line or on[1:-1])]["min_duration"] += 60 * minutes
    (out / f"{name}_{seed}.json").write_text(json.dumps(case)); (out / f"{name}_{seed}.order").write_text("".join(f"{e['train']} {e['operation']} {e['time']}\n" for e in plan))

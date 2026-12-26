"""Independent check of plans. Usage: check.py CASE.json PLAN.json ... (pairs). Prints one line per bad plan and the count.
Checks: allowed route, earliest starts, durations, one train per piece of track, score."""
import json, sys, collections
def check(case, plan):
    ev = collections.defaultdict(list)
    for e in plan["events"]: ev[e["train"]].append((e["operation"], e["time"]))
    use = collections.defaultdict(list)
    for n, ops in enumerate(case["trains"]):
        v = ev.get(n, [])
        if not v or v[0][0] != 0 or ops[v[-1][0]]["successors"]: return f"train {n}: route not complete"
        for (a, s), (b, t) in zip(v, v[1:]):
            if b not in ops[a]["successors"]: return f"train {n}: {a}->{b} not allowed"
            if t < s + ops[a]["min_duration"]: return f"train {n}: too fast at {a}"
            for r in ops[a].get("resources", []): use[r["resource"]].append((s, t + r.get("release_time", 0), n))
        for o, s in v:
            if s < ops[o].get("start_lb", 0): return f"train {n}: too early at {o}"
    for r, v in use.items():
        v.sort()
        for (s, t, n), (s2, t2, m) in zip(v, v[1:]):
            if s2 < t and n != m: return f"{r}: trains {n} and {m} together"
    score = 0
    for o in case["objective"]:
        t = dict(ev[o["train"]])[o["operation"]]; score += max(0, t - o["threshold"])
    if score != plan["objective_value"]: return f"score {score} is not {plan['objective_value']}"
if __name__ == "__main__":
    bad = 0; a = sys.argv[1:]
    for c, p in zip(a[::2], a[1::2]):
        m = check(json.load(open(c)), json.load(open(p)))
        if m: bad += 1; print(p, m)
    print(len(a) // 2, "plans,", bad, "bad")

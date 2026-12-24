"""Check every plan with DISPLIB's program and compare one method with the others.

Usage: python -I scripts/analyse_recovery.py CASES_DIR OUT_DIR CHECKER METHOD
Compared per base network (a case name without its delay seed): the mean log ratio, with 10,000 bootstrap samples.
"""
import csv, json, math, pathlib, random, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

folder, out, checker = map(pathlib.Path, sys.argv[1:4])
ours = sys.argv[4]
rows = [json.loads(line) for line in (out / "runs.jsonl").read_text().splitlines()]


def valid(r):
    if "score" not in r: return False
    text = subprocess.run([sys.executable, "-I", str(checker), f"{folder}/{r['case']}.json",
                           f"{out}/{r['case']}.{r['method']}.{r['seed']}.json"], capture_output=True, text=True).stdout
    return f"solution is feasible with objective value {r['score']}." in text


with ThreadPoolExecutor(4) as pool:
    for r, ok in zip(rows, pool.map(valid, rows)): r["valid"] = ok
with (out / "runs.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, sorted({k for r in rows for k in r})); w.writeheader(); w.writerows(rows)
print("runs", len(rows), "not valid", sum(not r["valid"] for r in rows), "longest", max(r.get("seconds", 0) for r in rows))
score = {}
for r in rows:
    if r["valid"]: score.setdefault((r["case"], r["method"]), []).append(r["score"])
mean = {k: st.mean(v) for k, v in score.items()}
cases = sorted({r["case"] for r in rows})
methods = sorted({r["method"] for r in rows})
safe = {r["case"]: r["first"] for r in rows if "first" in r}
print("case".ljust(18), "safe plan", *methods)
for c in cases: print(c.ljust(18), safe[c], *(round(mean[c, m]) for m in methods))
for m in methods:
    if m == ours: continue
    for name in ("", "nor4", "nor5"):
        groups = {}
        for c in cases:
            if c.startswith(name): groups.setdefault(c.rsplit("_", 1)[0], []).append(math.log(max(mean[c, ours], 1) / max(mean[c, m], 1)))
        logs = [st.mean(v) for v in groups.values()]
        if not logs: continue
        rng = random.Random(0)
        boot = sorted(st.mean(rng.choices(logs, k=len(logs))) for _ in range(10000))
        low, mid, high = (100 * (math.exp(v) - 1) for v in (boot[249], st.mean(logs), boot[9749]))
        a, b = (sum(mean[c, x] for c in cases if c.startswith(name)) for x in (ours, m))
        print(f"{ours} vs {m} {name or 'all'}: {mid:+.1f}% ({low:.1f} to {high:.1f}), better on {sum(v < 0 for v in logs)} of {len(logs)}, total {100 * (a / b - 1):+.1f}%")

"""Check every plan with DISPLIB's program and apply pass-rule-order.md.

Usage: python -I scripts/analyse_order.py RESULTS_DIR CHECKER BEST.json CASES_DIR...
BEST.json: best published score of each case.
"""
import csv, json, math, pathlib, random, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

out, checker, best_file = map(pathlib.Path, sys.argv[1:4])
folders = [pathlib.Path(p) for p in sys.argv[4:]]
BEST = json.loads(best_file.read_text())
rows = [json.loads(line) for line in (out / "runs.jsonl").read_text().splitlines()]


def source(case):
    return next(f / f"{case}.json" for f in folders if (f / f"{case}.json").exists())


def valid(r):
    if "score" not in r: return False
    plan = out / f"{r['case']}.{r['method']}.{r['seed']}.json"
    text = subprocess.run([sys.executable, "-I", str(checker), str(source(r["case"])), str(plan)],
                          capture_output=True, text=True).stdout
    return f"solution is feasible with objective value {r['score']}." in text


with ThreadPoolExecutor(4) as pool:
    for r, ok in zip(rows, pool.map(valid, rows)): r["valid"] = ok
names = sorted({k for r in rows for k in r})
with (out / "runs.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, names); w.writeheader(); w.writerows(rows)

score = {}
for r in rows:
    if r["valid"]: score.setdefault((r["case"], r["method"]), []).append(r["score"])
mean = {k: st.mean(v) for k, v in score.items()}
cases = sorted({r["case"] for r in rows})
main = [c for c in cases if (c, "old_10") in mean and (c.startswith("wab") or c.startswith("fresh"))]
groups = {"wab_small": [c for c in main if "wab_small" in c], "wab_large": [c for c in main if "wab_large" in c],
          "wab": [c for c in main if "wab" in c], "fresh": [c for c in main if "fresh" in c], "main": main}
known = {**{g: groups[g] for g in ("wab_small", "wab_large", "wab")},
         "small": [c for c in cases if c.startswith(("nor1", "nor2", "nor3"))],
         "nor4_large": [c for c in cases if c.startswith("nor4")], "nor5": [c for c in cases if c.startswith("nor5")]}


def compare(a, b, cs):
    logs = [math.log(mean[c, a] / mean[c, b]) for c in cs]
    rng = random.Random(0)
    boot = sorted(st.mean(rng.choices(logs, k=len(logs))) for _ in range(10000))
    return [100 * (math.exp(v) - 1) for v in (st.mean(logs), boot[249], boot[9749])] + [sum(v < 0 for v in logs), len(logs)]


print(f"runs {len(rows)}, valid {sum(r['valid'] for r in rows)}, longest 10 s run "
      f"{max(r.get('seconds', 0) for r in rows if r['method'].endswith('_10')):.2f}")
for r in rows:
    if not r["valid"]: print("NOT VALID", r["case"], r["method"], r["seed"], r.get("error"))
for b in ("old_10", "lns8_30", "order_only_10", "new_60"):
    for g, cs in groups.items():
        print("new_10 vs", b, g, "%+.1f%% (%.1f to %.1f), better %d of %d" % tuple(compare("new_10", b, cs)))
print("\nmean gap to best published, % (cases)")
for g, cs in known.items():
    if not cs: continue
    text = []
    for m in ("new_10", "new_60", "old_10", "lns8_30", "order_only_10"):
        if all((c, m) in mean for c in cs):
            gaps = [100 * (mean[c, m] / BEST[c] - 1) for c in cs]
            text.append(f"{m} {st.mean(gaps):.2f} (median {st.median(gaps):.2f}, below best {sum(x < 0 for x in gaps)})")
    print(g, len(cs), "; ".join(text))
print("\ncase, best, new_10 mean min max, new_60 mean min, old_10, lns8_30, order_only_10")
for c in cases:
    s, l = score[c, "new_10"], score.get((c, "new_60"), [0])
    print(c, BEST.get(c), round(st.mean(s)), min(s), max(s), round(st.mean(l)), min(l),
          *[round(mean.get((c, m), 0)) for m in ("old_10", "lns8_30", "order_only_10")])

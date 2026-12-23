"""Check every plan with DISPLIB's program and apply pass-rule.md.

Usage: python -I scripts/analyse.py RESULTS_DIR CASES_DIR CHECKER
"""
import csv, json, math, pathlib, random, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

SITE = {"nor4_large_1": 9551, "nor4_large_2": 8439, "nor4_large_3": 11985, "nor4_large_4": 13261, "nor4_large_5": 8043,
        "nor5_large_1": 72799, "nor5_large_2": 77118, "nor5_large_3": 70026, "nor5_large_4": 69519, "nor5_large_5": 67312,
        "nor5_small_1": 57554, "nor5_small_2": 66751, "nor5_small_3": 57446, "nor5_small_4": 58484, "nor5_small_5": 62744}
ZIB = {"nor4_large_1": 9551, "nor4_large_2": 8439, "nor4_large_3": 11985, "nor4_large_4": 13260, "nor4_large_5": 8043,
       "nor5_small_1": 57443, "nor5_small_2": 66751, "nor5_small_3": 57446, "nor5_small_4": 57361, "nor5_small_5": 62744,
       "nor5_large_1": 72713, "nor5_large_2": 76410, "nor5_large_3": 69910, "nor5_large_4": 69519, "nor5_large_5": 67277}
ZIB_SECONDS = {"nor4_large_1": 43.64, "nor4_large_2": 61.37, "nor4_large_3": 33.53, "nor4_large_4": 71.51, "nor4_large_5": 20.83,
               "nor5_small_1": 422.7, "nor5_small_2": 404.5, "nor5_small_3": 333.5, "nor5_small_4": 339.7, "nor5_small_5": 359.9,
               "nor5_large_1": 433.5, "nor5_large_2": 510.9, "nor5_large_3": 414.8, "nor5_large_4": 552.3, "nor5_large_5": 431.9}
BEST = {c: min(SITE[c], ZIB[c]) for c in SITE}
out, cases, checker = map(pathlib.Path, sys.argv[1:4])
rows = [json.loads(line) for line in (out / "runs.jsonl").read_text().splitlines()]


def valid(r):
    plan = out / f"{r['case']}.{r['method']}.{r['seed']}.json"
    text = subprocess.run([sys.executable, "-I", str(checker), str(cases / f"{r['case']}.json"), str(plan)],
                          capture_output=True, text=True).stdout
    return f"solution is feasible with objective value {r.get('score')}." in text


with ThreadPoolExecutor(4) as pool:
    for r, ok in zip(rows, pool.map(valid, rows)): r["valid"] = ok
names = sorted({k for r in rows for k in r})
with (out / "runs.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, names); w.writeheader(); w.writerows(rows)

mean = {}
for c in SITE:
    for m in {r["method"] for r in rows}:
        got = [r["score"] for r in rows if r["case"] == c and r["method"] == m]
        if got: mean[c, m] = st.mean(got)
methods = sorted({m for _, m in mean})


def compare(a, b, cs):
    logs = [math.log(mean[c, a] / mean[c, b]) for c in cs]
    rng = random.Random(0)
    boot = sorted(st.mean(rng.choices(logs, k=len(logs))) for _ in range(10000))
    return [100 * (math.exp(v) - 1) for v in (st.mean(logs), boot[249], boot[9749])] + [sum(v < 0 for v in logs), len(logs)]


print(f"runs {len(rows)}, valid {sum(r['valid'] for r in rows)}, longest 10 s run {max(r['seconds'] for r in rows if r['method'].endswith('_10')):.2f}")
groups = {"nor4_large": [c for c in SITE if c.startswith("nor4")], "nor5_small": [c for c in SITE if "5_small" in c],
          "nor5_large": [c for c in SITE if "nor5_large" in c]}
groups["nor5"] = groups["nor5_small"] + groups["nor5_large"]; groups["all"] = list(SITE)
print("\nmean gap to best published, %"); print(f"{'':26}" + "".join(f"{g:>12}" for g in groups))
for m in methods:
    print(f"{m:26}" + "".join(f"{st.mean(100 * (mean[c, m] / BEST[c] - 1) for c in cs):12.2f}" for cs in groups.values()))
rivals = [m for m in methods if m.startswith("lns") and m.endswith("_30")]
rival = min(rivals, key=lambda m: sum(mean[c, m] for c in SITE))
rival10 = min((m for m in methods if m.startswith("lns") and m.endswith("_10")), key=lambda m: sum(mean[c, m] for c in SITE))
print("\nrival", rival, rival10)
for a, b in (("ours_10", rival), ("ours_10", rival10), ("ours_30", rival), ("ours_10", "ours_one_attempt_10"), ("ours_one_attempt_10", rival), ("ours_10", "scratch_one_attempt_10")):
    for g in ("all", "nor4_large", "nor5"): print(a, "vs", b, g, "change %.1f%% (%.1f to %.1f), better %d of %d" % tuple(compare(a, b, groups[g])))
print("\ncase, trains-best, ours_10 mean, min, max, gap%, ours_60 mean, rival30 mean, published seconds")
for c in SITE:
    s = [r["score"] for r in rows if r["case"] == c and r["method"] == "ours_10"]
    print(c, BEST[c], round(mean[c, "ours_10"]), min(s), max(s), "%.2f" % (100 * (mean[c, "ours_10"] / BEST[c] - 1)), round(mean[c, "ours_60"]), min(r["score"] for r in rows if r["case"] == c and r["method"].startswith("ours")), round(mean[c, rival]), ZIB_SECONDS[c])

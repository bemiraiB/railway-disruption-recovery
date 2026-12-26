"""Compare settings on the practice cases (nor4_small) only.

Usage: python -I scripts/tune.py SEEDS "key=value key=value" "..." ...
Prints the mean gap to the best published score per setting.
"""
import json, subprocess, sys, statistics as st
from concurrent.futures import ThreadPoolExecutor
BEST = {"nor4_small_1": 8972, "nor4_small_2": 11217, "nor4_small_3": 7924, "nor4_small_4": 8189, "nor4_small_5": 12144}
def run(job):
    case, seed, text = job
    r = subprocess.run(["./solve", f"data/{case}.txt", "/dev/null", f"seed={seed}", *text.split()], capture_output=True, text=True)
    return json.loads(r.stdout)
if __name__ == "__main__":
    seeds = range(100, 100 + int(sys.argv[1]))
    for text in sys.argv[2:]:
        jobs = [(c, s, text) for c in BEST for s in seeds]
        with ThreadPoolExecutor(4) as pool: rows = list(pool.map(run, jobs))
        gaps = [100 * (r["score"] / BEST[j[0]] - 1) for j, r in zip(jobs, rows)]
        pre = [100 * (r["before_lns"] / BEST[j[0]] - 1) for j, r in zip(jobs, rows)] if "before_lns" in rows[0] else [0]
        print(f"{st.mean(gaps):6.2f}%  worst {max(gaps):6.2f}%  before LNS {st.mean(pre):6.2f}%  attempts {st.mean(r['attempts'] for r in rows):.0f}  {text}", flush=True)

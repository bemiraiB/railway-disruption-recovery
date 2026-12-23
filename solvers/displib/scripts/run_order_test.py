"""Run the train-order test: every method, case and seed, one run per pinned core.

Usage: python -I scripts/run_order_test.py OUT_DIR SECONDS   (resumes; stops starting runs after SECONDS)
"""
import json, pathlib, queue, random, subprocess, sys, threading, time

PRACTICE = {"wab_small_1", "wab_small_12", "wab_large_1", "wab_large_9"}
MAIN = [c for g in ("wab_small", "wab_large") for k in range(1, 17) if (c := f"{g}_{k}") not in PRACTICE]
MAIN += [f"fresh_{g}_{k}" for g in ("small", "large") for k in range(1, 6)]
SMALL = [f"nor1_critical_{k}" for k in range(10)] + [f"nor1_full_{k}" for k in (2, 3, 4)]
SMALL += [f"{g}_{k}" for g in ("nor2", "nor3") for k in range(1, 6)]
SEEN = [f"{g}_{k}" for g in ("nor4_large", "nor5_small", "nor5_large") for k in range(1, 6)]
METHODS = {"new_10": "seconds=10", "new_60": "seconds=60", "old_10": "order=0 seconds=10",
           "lns8_30": "method=lns order=0 seconds=30", "order_only_10": "method=lns order=0.95 seconds=10"}
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
stop = time.monotonic() + float(sys.argv[2])
log = out / "runs.jsonl"
done = {(r["case"], r["method"], r["seed"]) for r in map(json.loads, log.read_text().splitlines())} if log.exists() else set()
jobs = [(c, m, s) for c in MAIN for m in METHODS for s in range(3)]
jobs += [(c, m, s) for c in SMALL for m in ("new_10", "old_10") for s in range(3)]
jobs += [(c, m, s) for c in SEEN for m in ("new_10", "new_60") for s in range(3)]
random.Random(1).shuffle(jobs)
jobs = [j for j in jobs if j not in done]
todo = queue.Queue()
for job in jobs: todo.put(job)
lock = threading.Lock()


def worker(core: int) -> None:
    while time.monotonic() < stop:
        try: case, method, seed = todo.get_nowait()
        except queue.Empty: return
        plan = out / f"{case}.{method}.{seed}.json"
        r = subprocess.run(["taskset", "-c", str(core), "./solve", f"data/{case}.txt", str(plan), f"seed={seed}",
                            *METHODS[method].split()], capture_output=True, text=True)
        row = {"case": case, "method": method, "seed": seed, **(json.loads(r.stdout) if r.stdout else {"error": r.stderr})}
        with lock, log.open("a") as f: f.write(json.dumps(row) + "\n")


threads = [threading.Thread(target=worker, args=(c,)) for c in range(4)]
for t in threads: t.start()
for t in threads: t.join()
print("left", todo.qsize(), "of", len(jobs))

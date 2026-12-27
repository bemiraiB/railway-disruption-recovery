"""Run the recovery test: every method, case and seed, one run per pinned core, in a shuffled order.

Usage: python -I scripts/run_recovery_test.py CASES_DIR OUT_DIR NAME="key=value ..." ...
With CLASSES=DIR in the environment, DIR/CASE.txt gives the class of each train (see cpp/priority.hpp).
CASES_DIR holds CASE.txt (converted) and CASE.order (the running timetable). Finished runs are skipped.
"""
import json, os, pathlib, queue, random, subprocess, sys, threading

folder, out = map(pathlib.Path, sys.argv[1:3])
methods = dict(text.split("=", 1) for text in sys.argv[3:])
classes = os.environ.get("CLASSES")
seeds = int(os.environ.get("SEEDS", 3))
out.mkdir(parents=True, exist_ok=True)
log = out / "runs.jsonl"
done = {(r["case"], r["method"], r["seed"]) for r in map(json.loads, log.read_text().splitlines())} if log.exists() else set()
jobs = [(c.stem, m, s) for c in sorted(folder.glob("*.txt")) for m in methods for s in range(seeds)]
jobs = [j for j in jobs if j not in done]
random.Random(1).shuffle(jobs)
todo = queue.Queue()
for job in jobs: todo.put(job)
lock = threading.Lock()


def worker(core):
    while True:
        try: case, method, seed = todo.get_nowait()
        except queue.Empty: return
        r = subprocess.run(["taskset", "-c", str(core), "./solve", f"{folder}/{case}.txt", f"{out}/{case}.{method}.{seed}.json",
                            f"seed={seed}", f"timetable_file={folder}/{case}.order", *([f"classes={classes}/{case}.txt"] if classes and "priority=" in methods[method] else []), *methods[method].split()],
                           capture_output=True, text=True)
        row = {"case": case, "method": method, "seed": seed, **(json.loads(r.stdout) if r.stdout else {"error": r.stderr})}
        with lock, log.open("a") as f: f.write(json.dumps(row) + "\n")


threads = [threading.Thread(target=worker, args=(c,)) for c in map(int, os.environ.get("CORES", "0,1,2,3").split(","))]
for t in threads: t.start()
for t in threads: t.join()
print("done", len(jobs))

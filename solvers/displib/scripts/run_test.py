"""Run the frozen test: every method, case and seed, one run per pinned core.

Usage: python -I scripts/run_test.py OUT_DIR   (resumes; results in OUT_DIR/runs.jsonl)
"""
import json, pathlib, queue, random, subprocess, sys, threading

CASES = [f"{g}_{k}" for g in ("nor4_large", "nor5_small", "nor5_large") for k in range(1, 6)]
METHODS = {
    "ours_10": "method=arp seconds=10",
    "ours_30": "method=arp seconds=30",
    "ours_60": "method=arp seconds=60",
    "ours_one_attempt_10": "method=arp seconds=10 restart_share=0",
    "scratch_one_attempt_10": "method=arp seconds=10 restart_share=0 timetable=0",
    **{f"lns{g}_{s}": f"method=lns group={g} seconds={s}" for g in (4, 8, 16) for s in (10, 30)},
}
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
log = out / "runs.jsonl"
done = {(r["case"], r["method"], r["seed"]) for r in map(json.loads, log.read_text().splitlines())} if log.exists() else set()
jobs = [(c, m, s) for c in CASES for m in METHODS for s in range(3) if (c, m, s) not in done]
random.Random(1).shuffle(jobs)
todo = queue.Queue()
for job in jobs: todo.put(job)
lock = threading.Lock()

def worker(core: int) -> None:
    while True:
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

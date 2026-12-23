"""Automatic tests for the DISPLIB solver. Run: python -I tests/test_solver.py

They use tiny hand-made cases and DISPLIB's own checker (path in DISPLIB_CHECKER).
"""
import json, os, pathlib, random, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHECKER = os.environ["DISPLIB_CHECKER"]


def op(track=None, duration=0, earliest=0, after=()):
    held = [{"resource": track}] if track else []
    return {"start_lb": earliest, "min_duration": duration, "resources": held, "successors": list(after)}


def line_train(tracks, start, duration=30, due_slack=0):
    ops = [{"start_ub": 0, "min_duration": 0, "successors": [1]}]
    for k, track in enumerate(tracks):
        ops.append(op(track, duration, start + k * duration, [k + 2]))
    end = start + len(tracks) * duration
    ops.append(op(None, 0, end))
    return ops, end + due_slack


def case_of(trains):
    return {"trains": [t for t, _ in trains],
            "objective": [{"type": "op_delay", "train": i, "operation": len(t) - 1, "threshold": due, "coeff": 1}
                          for i, (t, due) in enumerate(trains)]}


class SolverTest(unittest.TestCase):
    def solve(self, case, *options):
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            source = folder / "case.json"
            source.write_text(json.dumps(case))
            subprocess.run([sys.executable, "-I", ROOT / "scripts/convert.py", folder, source], check=True)
            done = subprocess.run([ROOT / "solve", folder / "case.txt", folder / "plan.json", "seconds=0.3", *options],
                                  capture_output=True, text=True, check=True)
            check = subprocess.run([sys.executable, "-I", CHECKER, source, folder / "plan.json"],
                                   capture_output=True, text=True)
            self.assertIn("solution is feasible", check.stdout, check.stdout)
            result = json.loads(done.stdout)
            self.assertIn(f"objective value {result['score']}.", check.stdout)
            return result

    def test_followers_lose_exactly_the_gap(self):
        # Two trains, same track at the same time: one waits 30 s.
        case = case_of([line_train(["a"], 100), line_train(["a"], 100)])
        for method in ("arp", "lns"):
            self.assertEqual(self.solve(case, f"method={method}")["score"], 30)

    def test_head_on_trains_cannot_swap(self):
        # Opposite directions over a-b: the second one starts when both are clear: 60 s late.
        case = case_of([line_train(["a", "b"], 100), line_train(["b", "a"], 100)])
        for method in ("arp", "lns"):
            self.assertEqual(self.solve(case, f"method={method}")["score"], 60)

    def test_zero_second_steps_cannot_swap(self):
        case = case_of([line_train(["a", "b", "c"], 50, 0), line_train(["c", "b", "a"], 50, 0)])
        self.solve(case)

    def test_uses_the_free_side_track(self):
        ops = [{"start_ub": 0, "min_duration": 0, "successors": [1, 2]},
               op("a", 30, 100, [3]), op("b", 30, 100, [3]), op(None, 0, 130)]
        case = case_of([line_train(["a"], 100), (ops, 130)])
        self.assertEqual(self.solve(case, "method=arp")["score"], 0)

    def test_random_lines_are_always_valid(self):
        rng = random.Random(5)
        for number in range(25):
            tracks = [f"t{k}" for k in range(6)]
            trains = []
            for _ in range(rng.randint(2, 12)):
                route = tracks if rng.random() < 0.5 else tracks[::-1]
                trains.append(line_train(route, rng.randint(0, 200), rng.choice([0, 1, 20])))
            for method in ("arp", "lns"):
                self.solve(case_of(trains), f"method={method}", f"seed={number}", "seconds=0.1")

    def test_unsupported_cases_are_refused(self):
        case = case_of([line_train(["a"], 0)])
        case["trains"][0][1]["resources"].append({"resource": "z"})
        with self.assertRaises(subprocess.CalledProcessError):
            self.solve(case)


if __name__ == "__main__":
    unittest.main()

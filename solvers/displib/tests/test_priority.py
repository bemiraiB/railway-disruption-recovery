"""Automatic tests for train priority. Run: python -I tests/test_priority.py

DISPLIB_CHECKER is DISPLIB's own checker (or a program with the same output). It gets the weights as
the `coeff` of each train, so score and plan are checked independently of the solver.
"""
import json, os, pathlib, random, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from test_solver import CHECKER, SolverTest, case_of, line_train

SPRINT = ("method=mix", "order=0.3", "switch=0.005")
METHODS = (SPRINT, ("method=lns", "order=0.3"), ("method=lns2", "order=0.3"), ("method=push", "order=0.3"))


class PriorityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.counted = pathlib.Path(cls.folder.name) / "solve_counted"
        sources = sorted(map(str, (ROOT / "cpp").glob("*.cpp")))
        subprocess.run(["g++", "-std=c++20", "-O2", "-DCOUNTED_CLOCK", "-o", cls.counted, *sources], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def run_solver(self, folder, case, *options, program=ROOT / "solve"):
        (folder / "case.json").write_text(json.dumps(case))
        subprocess.run([sys.executable, "-I", ROOT / "scripts/convert.py", folder, folder / "case.json"], check=True)
        return subprocess.run([program, folder / "case.txt", folder / "plan.json", *options], capture_output=True, text=True)

    def solve(self, case, classes, weights, *options, events=None):
        """Weighted score of a plan that the independent checker accepts, and the lateness of each train."""
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            (folder / "classes").write_text("".join(f"{c}\n" for c in classes))
            (folder / "policy").write_text("".join(f"class {c} {w}\n" for c, w in weights.items()))
            if events:
                (folder / "order").write_text(events)
                options = (*options, f"timetable_file={folder}/order")
            done = self.run_solver(folder, case, f"priority={folder}/policy", f"classes={folder}/classes", "seconds=0.3", *options)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            weighted = json.loads(json.dumps(case))
            for part, c in zip(weighted["objective"], classes):
                part["coeff"] = weights[c]
            (folder / "weighted.json").write_text(json.dumps(weighted))
            check = subprocess.run([sys.executable, "-I", CHECKER, folder / "weighted.json", folder / "plan.json"],
                                   capture_output=True, text=True)
            self.assertIn("solution is feasible", check.stdout, check.stdout)
            score = json.loads(done.stdout)["score"]
            self.assertIn(f"objective value {score}.", check.stdout)
            exits = {(e["train"], e["operation"]): e["time"] for e in json.loads((folder / "plan.json").read_text())["events"]}
            return score, [max(0, exits[p["train"], p["operation"]] - p["threshold"]) for p in case["objective"]]

    def test_the_important_train_goes_first(self):
        # Same track, same time: whoever is less important waits 30 s, whichever train is listed first.
        case = case_of([line_train(["a"], 100), line_train(["a"], 100)])
        for classes, late in (((1, 4), [0, 30]), ((4, 1), [30, 0])):
            self.assertEqual(self.solve(case, classes, {1: 12, 4: 3}, "method=lns", "order=0.7"), (90, late))

    def test_many_light_trains_can_outweigh_one_important_train(self):
        # A slow important train or nine quick goods trains: weights are not a strict order.
        case = case_of([line_train(["a"], 0, 1000)] + [line_train(["a"], 1 + k, 1) for k in range(9)])
        classes = [1] + [4] * 9
        mild, _ = self.solve(case, classes, {1: 4, 4: 1}, "method=lns", "order=0.9", "check=1")
        self.assertLessEqual(mild, 200)
        _, late = self.solve(case, classes, {1: 1000, 4: 1}, "method=lns", "order=0.9", "check=1")
        self.assertEqual(late[0], 0)

    def test_every_method_is_valid_with_priority(self):
        rng = random.Random(23)
        for number in range(15):
            case, events = SolverTest.late_case(None, rng)
            classes = [rng.randint(1, 4) for _ in case["trains"]]
            for method in METHODS:
                for extra in ((), ("chart=1",)):
                    self.solve(case, classes, {1: 12, 2: 6, 3: 4, 4: 3}, *method, *extra, "check=1", f"seed={number}", events=events)

    def test_equal_weights_change_nothing(self):
        rng = random.Random(3)
        for number in range(6):
            case, events = SolverTest.late_case(None, rng)
            with tempfile.TemporaryDirectory() as name:
                folder = pathlib.Path(name)
                (folder / "order").write_text(events)
                (folder / "classes").write_text("1\n" * len(case["trains"]))
                (folder / "policy").write_text("class 1 1\n")
                for method in METHODS:
                    plans = []
                    for extra in ((), (f"priority={folder}/policy", f"classes={folder}/classes")):
                        done = self.run_solver(folder, case, *method, *extra, "seconds=2", f"seed={number}",
                                               f"timetable_file={folder}/order", program=self.counted)
                        plans.append((done.stdout, (folder / "plan.json").read_text()))
                    self.assertEqual(*plans)

    def test_bad_settings_are_refused(self):
        case = case_of([line_train(["a"], 100), line_train(["a"], 100)])
        good = "class 1 2  # note\n\n# comment\nclass 2 1\n"
        for policy, classes, ok in ((good, "1 0 7\n2\n", True), ("class 1 0\n", "1\n1\n", False), ("class 1 -3\n", "1\n1\n", False),
                                    ("class 1 0.5\n", "1\n1\n", False), ("class 1 2\nclass 1 3\n", "1\n1\n", False),
                                    ("klass 1 2\n", "1\n1\n", False), ("", "1\n1\n", False), (good, "1\n3\n", False), (good, "1\n", False)):
            with self.subTest(policy=policy, classes=classes), tempfile.TemporaryDirectory() as name:
                folder = pathlib.Path(name)
                (folder / "policy").write_text(policy)
                (folder / "classes").write_text(classes)
                done = self.run_solver(folder, case, "method=lns", "seconds=0.1", f"priority={folder}/policy", f"classes={folder}/classes")
                self.assertEqual(done.returncode == 0, ok, done.stderr)
                if not ok:
                    self.assertRegex(done.stderr, "policy|classes|weight")
        with tempfile.TemporaryDirectory() as name:  # one file without the other
            self.assertNotEqual(self.run_solver(pathlib.Path(name), case, "method=lns", "priority=x").returncode, 0)


if __name__ == "__main__":
    unittest.main()

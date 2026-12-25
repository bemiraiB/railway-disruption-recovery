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
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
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

    def test_order_search_is_valid_and_agrees_with_full_recalculation(self):
        # check=1 compares every accepted move with a calculation from scratch.
        rng = random.Random(7)
        for number in range(40):
            tracks = [f"t{k}" for k in range(8)]
            release = rng.choice([0, 0, 1, 45])
            trains = []
            for _ in range(rng.randint(3, 16)):
                route = tracks if rng.random() < 0.5 else tracks[::-1]
                ops, due = line_train(route, rng.randint(0, 300), rng.choice([0, 1, 20]))
                # A free side track half way.
                middle = len(ops) // 2
                side = {**ops[middle], "resources": [{"resource": f"side{rng.randint(0, 1)}"}]}
                ops = ops[:middle + 1] + [side] + ops[middle + 1:]
                for k, step in enumerate(ops):
                    step["successors"] = [k + 1] if k + 1 < len(ops) else []
                ops[middle - 1]["successors"] = [middle, middle + 1]
                ops[middle]["successors"] = [middle + 2]
                trains.append((ops, due))
            case = case_of(trains)
            for ops, _ in trains:
                for step in ops:
                    for held in step.get("resources", []):
                        held["release_time"] = release
            for method in ("arp", "lns"):
                self.solve(case, f"method={method}", f"seed={number}", "seconds=0.15", "check=1")

    def test_release_time_is_waited_for(self):
        case = case_of([line_train(["a"], 100), line_train(["a"], 100)])
        for ops in case["trains"]:
            ops[1]["resources"][0]["release_time"] = 50
        for options in (("order=0",), ("order=0.7",), ("method=lns", "order=0")):
            self.assertEqual(self.solve(case, *options)["score"], 80)

    def test_train_standing_on_a_track_blocks_it(self):
        # The second train stands on a from second 0 and may leave after 500 s.
        standing = [{"start_ub": 0, "min_duration": 0, "resources": [{"resource": "a"}], "successors": [1]},
                    op("b", 10, 500, [2]), op(None, 0, 510)]
        case = case_of([line_train(["a"], 100), (standing, 510)])
        for options in (("order=0",), ("order=0.7",), ("method=lns", "order=0")):
            self.assertEqual(self.solve(case, *options)["score"], 400)

    def test_order_search_turns_a_bad_order(self):
        # The slow train is first by departure; letting nine fast ones pass is far better.
        trains = [line_train(["a"], 0, 1000)] + [line_train(["a"], 1 + k, 1) for k in range(9)]
        result = self.solve(case_of(trains), "method=lns", "order=0.9", "kick=0", "check=1")
        self.assertLessEqual(result["score"], 50)

    def late_case(self, rng):
        """Trains on one line with a running timetable (valid by construction) and late departures."""
        tracks = [f"t{k}" for k in range(6)]
        trains, order, clock = [], [], 0
        for number in range(rng.randint(3, 10)):
            route = tracks if rng.random() < 0.5 else tracks[::-1]
            ops, due = line_train(route, clock, 30)
            late = rng.choice([0, 0, 200, 500])
            for k in range(1, len(ops)):
                ops[k]["start_lb"] = clock + late if k == 1 else 0
                order.append((clock + 30 * (k - 1), number, k))
            order.append((0, number, 0))
            trains.append((ops, due))
            clock += rng.choice([181, 200, 240])
        events = "".join(f"{train} {op} {time}\n" for time, train, op in sorted(order, key=lambda e: (e[0], e[2])))
        return case_of(trains), events

    def test_rivals_are_valid_after_late_departures(self):
        rng = random.Random(11)
        for number in range(20):
            case, events = self.late_case(rng)
            with tempfile.TemporaryDirectory() as name:
                order = pathlib.Path(name) / "case.order"
                order.write_text(events)
                scores = [self.solve(case, f"timetable_file={order}", "order=0", f"seed={number}", "seconds=0.1", *options)["score"]
                          for options in (("method=lns2",), ("method=push",), ("method=push", "ban_train=1", "bounded=0"),
                                          ("method=mix",), ("method=mix", "repeat=push"))]
            self.assertLess(max(scores), 5000)

    def test_handover_follows_the_stall_rule(self):
        rng = random.Random(5)
        for number in range(8):
            case, events = self.late_case(rng)
            with tempfile.TemporaryDirectory() as name:
                order = pathlib.Path(name) / "case.order"
                order.write_text(events)
                run = lambda *options: self.solve(case, f"timetable_file={order}", f"seed={number}", "seconds=0.4",
                                                  "order=0.3", "check=1", "method=mix", *options)
                stalled, fixed = run("switch=0.99"), run("switch=0")
                run("switch=0.005", "repeat=push")
            self.assertLess(stalled["handed_over"], 0.2)
            self.assertGreaterEqual(fixed["handed_over"], 0.6 * fixed["seconds"])

    def test_unsupported_cases_are_refused(self):
        case = case_of([line_train(["a"], 0)])
        case["trains"][0][1]["resources"].append({"resource": "z"})
        with self.assertRaises(subprocess.CalledProcessError):
            self.solve(case)


if __name__ == "__main__":
    unittest.main()

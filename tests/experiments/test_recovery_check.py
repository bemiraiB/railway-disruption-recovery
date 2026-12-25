"""Tests of the recovery test: its plan, one run, the statistics and the verdict.

Purpose:
    Check that the committed test plan loads, that breakdowns are the same for
    every method, that a run writes a checked plan and is not repeated, and
    that every pass rule passes and fails when it should.

Inputs:
    ``configs/recovery/check.yaml``, the golden problem and made-up run tables.

Outputs:
    Test pass or fail.

Example:
    pytest tests/experiments/test_recovery_check.py
"""

from __future__ import annotations

import pickle
from dataclasses import replace

import pandas as pd
import pytest
from tests.golden_cases import golden_problem
from tests.paths import CONFIGS

from rail_recovery.core.plan_check import find_plan_error
from rail_recovery.core.pricing import PricedRepairSettings
from rail_recovery.core.recovery import HandoverSettings, RecoveryMethod
from rail_recovery.experiments.recovery import timetables
from rail_recovery.experiments.recovery.analysis import RIVALS, analyse, compare
from rail_recovery.experiments.recovery.breakdowns import Breakdown, start_breakdown
from rail_recovery.experiments.recovery.config import RecoveryCheck, load_recovery_check
from rail_recovery.experiments.recovery.runner import run_all

CHECK = CONFIGS / "recovery" / "check.yaml"


def test_the_handover_can_be_switched_on_and_off():
    check = load_recovery_check(CONFIGS / "recovery" / "handover.yaml")
    handover = {method.name: method.settings.handover for method in check.methods}
    assert handover.pop("old_sprint") is None
    assert handover == dict.fromkeys(("sprint", "lns2_h", "push_h"), HandoverSettings())


def test_the_committed_plan_loads():
    check = load_recovery_check(CHECK)
    methods = {method.name: method.settings for method in check.methods}
    assert set(methods) == {"safe_mix", "priced_mix", "lns_30s", *RIVALS}
    assert methods["safe_mix"].method is RecoveryMethod.SAFE_MIX
    assert isinstance(methods["arp"], PricedRepairSettings)
    assert {name: s.time_budget_seconds for name, s in methods.items() if name != "lns_30s"} == (
        dict.fromkeys(set(methods) - {"lns_30s"}, 10.0)
    )
    assert [(b.trains, b.steps) for b in check.breakdowns] == [(1, 30), (5, 100)]
    assert len(check.solver_seeds) == 3


@pytest.mark.parametrize(
    "options", ["{method: other, budget: 1}", "{method: arp, budget: 1, x: 2}"]
)
def test_unknown_options_are_rejected(tmp_path, options):
    path = tmp_path / "bad.yaml"
    path.write_text(f"solver_seeds: [0]\nbreakdowns: {{}}\nmethods:\n  x: {options}\n")
    with pytest.raises(ValueError):
        load_recovery_check(path)


@pytest.mark.sim
def test_the_timetable_is_valid_and_breakdowns_repeat(monkeypatch):
    pytest.importorskip("flatland")
    monkeypatch.setattr(timetables, "ROUND_SECONDS", 0.1)
    problem = timetables.without_breakdowns(golden_problem())
    now = problem.current_time
    assert all(t.earliest_move_time <= now + 1 for t in problem.trains if t.status.name == "ON_MAP")
    breakdown = Breakdown("test", trains=2, steps=20, wait_steps=5)
    timetable, delays = timetables.improve_timetable(problem, rounds=2)
    assert delays == sorted(delays, reverse=True)
    first, second = (start_breakdown(timetable, 1, breakdown) for _ in range(2))
    assert first[1] == second[1]
    assert [t.earliest_move_time for t in first[0].trains if t.handle in first[1]] == [
        now + 5 + 20
    ] * len(first[1])
    assert find_plan_error(timetable, [t.reference_path for t in timetable.trains]) is None


@pytest.mark.sim
def test_runs_are_checked_and_not_repeated(tmp_path):
    pytest.importorskip("flatland")
    (tmp_path / "timetables").mkdir()
    timetable = timetables.without_breakdowns(golden_problem())
    (tmp_path / "timetables" / "20_1.pkl").write_bytes(pickle.dumps(timetable))
    check = load_recovery_check(CHECK)
    methods = tuple(
        replace(m, settings=replace(m.settings, time_budget_seconds=0.1)) for m in check.methods
    )
    short = RecoveryCheck(methods, (Breakdown("big", 2, 20, wait_steps=5),), (0,))
    for _ in range(2):
        runs = pd.read_csv(run_all(short, tmp_path, cpus=[0]))
        assert sorted(runs["method"]) == sorted(m.name for m in check.methods)
    assert runs["plan_error"].isna().all()
    assert (runs["late"] == runs["broken_late"] + runs["knock_on"]).all()
    assert (runs["late"] >= runs["net"]).all()


def table(ours=50, priced=50, error="", seconds=10.0, first=0.2):
    """Runs on 6 maps per case; every rival adds 100 and MAPF-LNS with 30 s adds 80."""
    late = {"safe_mix": ours, "priced_mix": priced, "lns_30s": 80, **dict.fromkeys(RIVALS, 100)}
    return pd.DataFrame(
        {
            "trains": trains, "map_seed": seed, "breakdown": breakdown, "method": method,
            "solver_seed": 0, "budget": 30 if method == "lns_30s" else 10,
            "late": value + seed, "net": value, "broken_late": 1, "knock_on": value + seed - 1,
            "late_trains": 5, "seconds": seconds if method == "safe_mix" else 10.0,
            "plan_error": error if method == "safe_mix" else "",
            "first_plan_seconds": first if method == "safe_mix" else None,
            "complete": 1, "adopted": 1,
        }
        for trains in (200, 400) for breakdown in ("small", "big")
        for seed in range(6) for method, value in late.items()
    )  # fmt: skip


def verdict(tmp_path, runs):
    runs.to_csv(tmp_path / "runs.csv", index=False)
    return analyse(tmp_path / "runs.csv", tmp_path)


def test_a_clear_win_passes_every_rule(tmp_path):
    result = verdict(tmp_path, table())
    assert not result.pop("prices stay in")
    assert all(result.values())
    assert (tmp_path / "summary.csv").exists()
    assert (tmp_path / "comparisons.csv").exists()


@pytest.mark.parametrize(
    ("changes", "failed"),
    [
        ({"error": "trains 1 and 2 share cell 3 at 4"}, {"1 valid and on time"}),
        ({"seconds": 10.6}, {"1 valid and on time"}),
        ({"first": 1.2}, {"2 first plan within 1 s"}),
        ({"ours": 85}, {"3 main rule", "4 beats 30 s MAPF-LNS"}),
        ({"ours": 110}, {"3 main rule", "4 beats 30 s MAPF-LNS", "5 never clearly worse"}),
    ],
)
def test_each_rule_can_fail(tmp_path, changes, failed):
    result = verdict(tmp_path, table(**changes))
    result.pop("prices stay in")
    assert {rule for rule, passed in result.items() if not passed} == failed


def test_one_strong_rival_is_enough_to_fail_the_main_rule(tmp_path):
    runs = table()
    runs.loc[runs["method"] == "lns2", "late"] = 55
    assert not verdict(tmp_path, runs)["3 main rule"]


def test_prices_stay_only_when_they_help(tmp_path):
    assert verdict(tmp_path, table(priced=40))["prices stay in"]
    assert not verdict(tmp_path, table(priced=49.5))["prices stay in"]


def test_compare_needs_the_same_maps():
    runs = table()
    missing = runs[~((runs["method"] == "lns") & (runs["map_seed"] == 0))]
    with pytest.raises(ValueError, match="same maps"):
        compare(missing, (400, "big"), "safe_mix", "lns")
    row = compare(runs, (400, "big"), "safe_mix", "lns")
    assert row["wins"] == 6
    assert row["typical_low"] <= row["typical_percent"] <= row["typical_high"] < 0

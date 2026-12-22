"""Tests of the MAPF-ARP comparison: method list, one run, statistics and verdict.

Purpose:
    Check that the committed method list loads, that a run writes a checked
    plan and is not repeated after a restart, and that the pass rule passes
    and fails when it should.

Inputs:
    ``configs/pricing/check.yaml``, the golden problem and made-up run tables.

Outputs:
    Test pass or fail.

Example:
    pytest tests/experiments/test_pricing_check.py
"""

from __future__ import annotations

import pickle
from dataclasses import replace

import pandas as pd
import pytest
from tests.golden_cases import golden_problem
from tests.paths import CONFIGS

from rail_recovery.core.pricing import PricingSettings, PricingStart
from rail_recovery.experiments.pricing.analysis import analyse, compare
from rail_recovery.experiments.pricing.runner import CheckConfig, load_check_config, run_all


def test_the_committed_methods_load():
    config = load_check_config(CONFIGS / "pricing" / "check.yaml")
    methods = {method.name: method for method in config.methods}
    assert methods["lns_4"].pricing is None
    assert methods["arp_trains"].pricing == PricingSettings.trains()
    assert methods["arp_paper"].pricing == PricingSettings.paper()
    assert methods["arp_scratch"].pricing.starts == (PricingStart.SCRATCH,)
    assert not methods["arp_no_sections"].pricing.section_prices

    repair = load_check_config(CONFIGS / "pricing" / "repair_check.yaml")
    assert {m.name: m for m in repair.methods}["arp_time_step"].pricing.search.value == "time_step"


def test_unknown_options_are_rejected(tmp_path):
    for options in ("{engine: lns, budget: 1, preset: paper}", "{engine: other, budget: 1}"):
        path = tmp_path / "bad.yaml"
        path.write_text(f"solver_seeds: [0]\ncheckpoints: [1]\nmethods:\n  x: {options}\n")
        with pytest.raises(ValueError):
            load_check_config(path)


@pytest.mark.sim
def test_runs_are_checked_and_not_repeated(tmp_path):
    pytest.importorskip("flatland")
    (tmp_path / "problems").mkdir()
    (tmp_path / "problems" / "20_1.pkl").write_bytes(pickle.dumps(golden_problem()))
    config = load_check_config(CONFIGS / "pricing" / "check.yaml")
    methods = tuple(
        replace(method, budget_seconds=0.2)
        for method in config.methods
        if method.name in ("lns_4", "arp_trains")
    )
    short = CheckConfig(methods, solver_seeds=(0,), checkpoints=(0.1, 0.2, 5))
    for _ in range(2):
        runs = pd.read_csv(run_all(short, tmp_path, cpus=[0]))
        assert sorted(runs["method"]) == ["arp_trains", "lns_4"]
    assert runs["plan_error"].isna().all()
    assert runs["delay_5s"].isna().all()
    assert (runs["delay_0.2s"] <= runs["initial_delay"]).all()


def table(new_delay, plan_error="", seconds=10.0):
    """Runs on 6 scenarios where the rival leaves 100 at 10 s and 80 at 30 s."""
    rows = []
    for scenario in range(6):
        for method in ("lns_4", "lns_8", "arp_trains", "arp_trains_30s"):
            lns = method.startswith("lns_")
            worse = 5 if method == "lns_4" else 0
            rows.append(
                {
                    "trains": 400,
                    "scenario_seed": scenario,
                    "method": method,
                    "solver_seed": 0,
                    "initial_delay": 120,
                    "budget": 10 if method == "arp_trains" else 30,
                    "seconds": seconds if method == "arp_trains" else 30.0,
                    "plan_error": plan_error,
                    "delay_10s": 100 + worse if lns else new_delay + scenario,
                    "delay_30s": 80 + worse if lns else 50,
                }
            )
    return pd.DataFrame(rows)


def test_the_rival_is_the_better_group_size():
    row = compare(table(60), 400, "arp_trains", 10, 30)
    assert row["rival"] == "lns_8"
    assert row["wins"] == 6
    assert row["low_percent"] < row["change_percent"] < row["high_percent"] < 0


@pytest.mark.parametrize(
    ("runs", "expected"),
    [
        (table(60), (True, True, True)),
        (table(79), (False, True, True)),
        (table(60, plan_error="trains 1 and 2 share cell 3 at 4"), (True, False, True)),
        (table(60, seconds=11.0), (True, True, False)),
    ],
)
def test_the_verdict_follows_the_pass_rule(tmp_path, runs, expected):
    path = tmp_path / "runs.csv"
    runs.to_csv(path, index=False)
    verdict = analyse(path, tmp_path)
    assert tuple(verdict.values()) == expected
    assert (tmp_path / "summary.csv").exists() and (tmp_path / "comparisons.csv").exists()

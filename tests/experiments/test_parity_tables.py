"""Tests of the parity bookkeeping: failed runs, paired differences, paper table.

Purpose:
    Check, without running any solver, that runs which found no plan are kept
    out of the averages but counted, that paired differences use only scenarios
    both programs solved, and that the paper comparison averages correctly.

Inputs:
    Small hand-written ``runs.csv`` files in a temporary folder.

Outputs:
    Test pass or fail.

Example:
    pytest tests/experiments/test_parity_tables.py
"""

from __future__ import annotations

import csv

import pytest

from rail_recovery.experiments.parity.analysis import _relative
from rail_recovery.experiments.parity.paper import compare_with_paper
from rail_recovery.experiments.parity.runner import (
    RUN_FIELDS,
    ParityTask,
    _run_task,
    load_parity_config,
)


def _write_runs(folder, rows):
    with (folder / "runs.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RUN_FIELDS)
        writer.writeheader()
        for engine, scenario, initial, final, success in rows:
            writer.writerow({
                "engine": engine, "map_name": "m", "num_agents": 10, "scenario": scenario,
                "seed": 0, "initial_cost": initial, "final_cost": final,
                "sum_of_distances": 100 if success else -1, "iterations": 5,
                "initial_seconds": 0.1, "success": int(success), "error": "",
            })  # fmt: skip


def test_relative_pairs_only_shared_scenarios_and_handles_zero():
    ours = {1: [110.0], 2: [0.0], 3: [50.0]}
    ref = {1: [100.0], 2: [0.0], 4: [70.0]}
    assert _relative(ours, ref).tolist() == pytest.approx([0.1, 0.0])


def test_paper_table_counts_failures_and_averages_solved_runs(tmp_path):
    _write_runs(tmp_path, [
        ("ours", 1, 120, 104, True), ("ours", 2, -1, -1, False),
        ("reference", 1, 130, 106, True), ("reference", 2, 140, 110, True),
    ])  # fmt: skip
    row = {"map": "m", "agents": 10, "group_size": 4, "reference_init": "PPS",
           "paper": {"initial": 30, "final": 7, "subopt": 1.07}}  # fmt: skip
    (table,) = compare_with_paper(tmp_path, [row])
    assert table["instances"] == 2
    assert (table["ours_solved"], table["reference_solved"]) == (1, 2)
    assert table["ours_final_delay"] == 4
    assert table["reference_final_delay"] == 8
    assert table["reference_subopt"] == pytest.approx(1.08)
    assert (tmp_path / "paper_comparison.csv").exists()


def test_a_run_that_cannot_start_is_recorded_as_failed(tmp_path):
    config_path = tmp_path / "c.yaml"
    config_path.write_text(
        "data_dir: .\nreference_binary: missing.exe\n"
        "maps:\n  - {map: nowhere, agents: 3, group_size: 2, reference_init: PPS}\n"
        "scenarios: [1]\nseeds: [0]\n",
        encoding="utf-8",
    )
    config = load_parity_config(config_path)
    assert config.maps[0].reference_init == "PPS"
    for engine in ("ours", "reference"):
        _, row, curve = _run_task(config, ParityTask(engine, "nowhere", 3, 1, 0))
        assert row["success"] == 0 and row["error"] and curve == []


def test_our_first_plan_follows_the_row(tmp_path):
    config_path = tmp_path / "c.yaml"
    config_path.write_text(
        "data_dir: .\nreference_binary: missing.exe\nours_init: same\n"
        "maps:\n"
        "  - {map: a, agents: 3, group_size: 2, reference_init: PPS}\n"
        "  - {map: b, agents: 3, group_size: 2, reference_init: EECBS, ours_init: PP}\n"
        "scenarios: [1]\nseeds: [0]\n",
        encoding="utf-8",
    )
    config = load_parity_config(config_path)
    assert [m.ours_init for m in config.maps] == ["orig-PPS", "PP"]
    config_path.write_text(config_path.read_text().replace("ours_init: same", "ours_init: X"))
    with pytest.raises(ValueError):
        load_parity_config(config_path)

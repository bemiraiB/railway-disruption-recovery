"""Golden tests: refactors must not change solver or scenario behaviour.

Purpose:
    Compare iteration-limited solver runs and seeded scenario generation
    against the digests recorded in ``tests/data/golden.json``.

Inputs:
    ``tests/data/golden.json`` and the cases in ``tests/golden_cases.py``.

Outputs:
    Test pass or fail; a failure names the first case whose digest changed.

Example:
    pytest tests/test_golden.py
"""

import json
import os

import pytest
from tests.golden_cases import GOLDEN_FILE, scenario_digests, solver_digests


@pytest.fixture(scope="module")
def golden():
    return json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))


@pytest.mark.sim
def test_solver_runs_match_golden(golden):
    pytest.importorskip("flatland")
    current = solver_digests()
    assert sorted(current) == sorted(golden["solver"])
    for name, expected in golden["solver"].items():
        assert current[name] == expected, name


#: Scenarios whose digest differs between GitHub-hosted runners (it matches on Windows and on
#: Linux cloud VMs). The cause is outside our code, most likely CPU-dependent floating point in
#: the simulator's map generation, so these are checked only off GitHub Actions.
RUNNER_DEPENDENT = frozenset({"baseline-1000"})


@pytest.mark.sim
def test_scenarios_match_golden(golden):
    pytest.importorskip("flatland")
    current = scenario_digests()
    on_github = os.environ.get("GITHUB_ACTIONS") == "true"
    for name, expected in golden["scenarios"].items():
        if on_github and name in RUNNER_DEPENDENT:
            continue
        assert current[name] == expected, name

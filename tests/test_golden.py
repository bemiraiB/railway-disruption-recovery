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
import sys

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


@pytest.mark.sim
@pytest.mark.skipif(
    sys.version_info[:2] != (3, 11),
    reason="Flatland generates the 40-train baseline network differently on Python 3.10; "
    "the digests are recorded on Python 3.11, the project's reference version",
)
def test_scenarios_match_golden(golden):
    pytest.importorskip("flatland")
    current = scenario_digests()
    for name, expected in golden["scenarios"].items():
        assert current[name] == expected, name

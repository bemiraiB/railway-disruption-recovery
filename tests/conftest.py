import warnings
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIGS = REPO_ROOT / "configs"


@pytest.fixture(autouse=True)
def _quiet_flatland_generator_warnings():
    # Flatland's sparse generator warns when it places fewer cities than asked.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning, module="flatland")
        yield


@pytest.fixture(scope="session")
def smoke_scenario_config():
    pytest.importorskip("flatland")
    from rail_recovery.adapters.flatland.scenarios import load_scenario_config

    return load_scenario_config(CONFIGS / "scenarios" / "smoke.yaml")

"""Scenario slots: which seeds make up the development, training and test sets.

Purpose:
    Turn a (base seed, slot index) pair into a disruption scenario, retrying
    with a shifted seed when a seed produces no qualifying breakdown, so every
    experiment draws the same scenarios for the same split.

Inputs:
    A scenario config, a base seed, a slot index and the number of attempts.

Outputs:
    ``(seed, scenario)`` for the slot, or ``(None, None)`` when every attempt
    failed. The named splits are listed in :data:`SPLITS`.

Example:
    >>> seed, scenario = scenario_for_slot(config, base_seed=2000, index=3)
    >>> seed
    2003
"""

from __future__ import annotations

from rail_recovery.adapters.flatland.scenarios import (
    DisruptionScenario,
    NoDisruptionError,
    ScenarioConfig,
    generate_disruption_scenario,
)

#: Seed offset between retries of one scenario slot when a seed has no disruption.
SEED_RETRY_STRIDE = 100_000

#: Base seeds of the data splits (design: Training method, step 1).
SPLITS: dict[str, int] = {"development": 1000, "training": 2000, "test": 3000}


def scenario_for_slot(
    config: ScenarioConfig, base_seed: int, index: int, max_attempts: int = 5
) -> tuple[int | None, DisruptionScenario | None]:
    """Generate the scenario of slot ``index``; seed ``base_seed + index`` first."""
    for attempt in range(max_attempts):
        seed = base_seed + index + attempt * SEED_RETRY_STRIDE
        try:
            return seed, generate_disruption_scenario(config, seed)
        except NoDisruptionError:
            continue
    return None, None

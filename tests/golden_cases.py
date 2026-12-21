"""Golden cases that pin the solver's and scenario generator's exact behaviour.

Purpose:
    Define deterministic, iteration-limited solver runs and scenario
    generations, and reduce each result to a short digest. Refactors of the
    C++ core or the package layout must leave every digest unchanged.

Inputs:
    Nothing at import time; each ``*_digests`` function runs its cases.

Outputs:
    Dictionaries mapping a case name to a digest string or curve list, stored
    in ``tests/data/golden.json`` by ``tests/data/make_golden.py``.

Example:
    >>> digests = solver_digests()
    >>> sorted(digests)[0]
    'smoke2-delay_based-agent_id-seed0'
"""

import hashlib
from pathlib import Path

from rail_recovery.adapters.lns.solver import solve
from rail_recovery.core.domain import (
    InitialSolution,
    Neighbourhood,
    RepairProblem,
    ReplanOrder,
    SearchMode,
)
from rail_recovery.core.settings import SearchSettings

GOLDEN_FILE = Path(__file__).parent / "data" / "golden.json"
CONFIGS = Path(__file__).resolve().parents[1] / "configs"
#: Orders that existed when the golden file was made; later orders are not pinned.
PINNED_ORDERS = ("random", "most_delayed_first", "shortest_route_first", "agent_id")
#: Rules pinned in legacy mode (the earlier behaviour).
LEGACY_RULES = (Neighbourhood.RANDOM, Neighbourhood.DELAY_BASED)
#: Rules pinned in MAPF-LNS (original) mode.
ORIGINAL_RULES = (
    Neighbourhood.RANDOM,
    Neighbourhood.AGENT_BASED,
    Neighbourhood.MAP_BASED,
    Neighbourhood.ADAPTIVE,
)
SCENARIO_CASES = (("smoke", 1), ("smoke", 2), ("smoke", 3), ("baseline", 1000))


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def golden_problem() -> RepairProblem:
    """The replanning problem of the smoke scenario with seed 2 (delayed trains)."""
    from rail_recovery.adapters.flatland.scenarios import (
        generate_disruption_scenario,
        load_scenario_config,
    )

    config = load_scenario_config(CONFIGS / "scenarios" / "smoke.yaml")
    return generate_disruption_scenario(config, 2).problem


def solver_digests() -> dict[str, dict[str, object]]:
    """Curve and path digest of iteration-limited runs for every pinned setting."""
    problem = golden_problem()
    digests: dict[str, dict[str, object]] = {}
    cases = [(SearchMode.LEGACY, rule, order) for rule in LEGACY_RULES for order in PINNED_ORDERS]
    cases += [(SearchMode.ORIGINAL, rule, "random") for rule in ORIGINAL_RULES]
    for mode, neighbourhood, order_name in cases:
        for seed in (0, 7):
            settings = SearchSettings(
                group_size=4,
                max_iterations=40,
                neighbourhood=neighbourhood,
                replan_order=ReplanOrder(order_name),
                seed=seed,
                stop_at_zero_delay=False,
                mode=mode,
            )
            result = solve(problem, settings, InitialSolution.DELAY_PROPAGATION)
            prefix = "smoke2" if mode is SearchMode.LEGACY else "smoke2-original"
            name = f"{prefix}-{neighbourhood.value}-{order_name}-seed{seed}"
            digests[name] = {
                "curve": [[p.iteration, p.total_delay] for p in result.curve],
                "paths": _sha(repr(result.paths)),
                "iterations": result.iterations,
            }
    return digests


def scenario_digests() -> dict[str, str]:
    """Digest of the replanning problem of a few seeded disruption scenarios."""
    from rail_recovery.adapters.flatland.scenarios import (
        generate_disruption_scenario,
        load_scenario_config,
    )

    digests = {}
    for config_name, seed in SCENARIO_CASES:
        config = load_scenario_config(CONFIGS / "scenarios" / f"{config_name}.yaml")
        scenario = generate_disruption_scenario(config, seed)
        fields = (scenario.time_step, scenario.broken_trains, scenario.problem.trains)
        digests[f"{config_name}-{seed}"] = _sha(repr(fields))
    return digests

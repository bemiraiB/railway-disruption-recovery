"""Tests of the MAPF-LNS rules (original mode) and the classic MAPF grid mode.

Purpose:
    Check that the engine's MAPF-LNS mode keeps only strictly better plans,
    that every neighbourhood rule runs and the adaptive weights move, that the
    stay-at-target (classic MAPF) mode produces valid plans, and that the
    legacy mode is still the default nowhere but where it is asked for.

Inputs:
    Small hand-written grids and MovingAI-format files written to a temp folder.

Outputs:
    Test pass or fail.

Example:
    pytest tests/adapters/test_mapf_lns_rules.py
"""

from __future__ import annotations

import pytest
import rail_recovery._lns_core as _lns_core

from rail_recovery.adapters.movingai import grid_transitions, load_map, solve_movingai
from rail_recovery.core.domain import Neighbourhood, SearchMode
from rail_recovery.core.settings import SearchSettings

MAP = """type octile
height 6
width 8
map
........
..@@....
........
....@@..
........
........
"""
TASKS = [
    (0, 0, 5, 7),
    (5, 7, 0, 0),
    (0, 7, 5, 0),
    (5, 0, 0, 7),
    (2, 0, 2, 7),
    (2, 7, 2, 0),
    (4, 0, 4, 7),
    (4, 7, 4, 0),
    (0, 3, 5, 3),
    (5, 4, 0, 4),
]


@pytest.fixture()
def instance(tmp_path):
    map_path = tmp_path / "tiny.map"
    map_path.write_text(MAP, encoding="utf-8")
    lines = ["version 1"] + [
        f"0\ttiny.map\t8\t6\t{sc}\t{sr}\t{gc}\t{gr}\t0" for sr, sc, gr, gc in TASKS
    ]
    scen_path = tmp_path / "tiny.scen"
    scen_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return map_path, scen_path


def _session(map_path, scen_path, seed=0):
    grid = load_map(map_path)
    graph = _lns_core.RailGraph(grid.height, grid.width, grid_transitions(grid))
    agents = []
    for index, (sr, sc, gr, gc) in enumerate(TASKS):
        spec = _lns_core.AgentSpec()
        spec.id = index
        spec.status = _lns_core.AgentStatus.ON_MAP
        spec.current_state = (sr * grid.width + sc) * 4
        spec.target_cell = gr * grid.width + gc
        agents.append(spec)
    return _lns_core.LnsSession(graph, agents, 0, 500, seed, stay_at_target=True)


def _assert_valid_mapf_plan(session):
    paths = [[state // 4 for state in path.states] for path in session.paths]
    horizon = max(len(p) for p in paths) + 1

    def at(path, t):
        return path[min(t, len(path) - 1)]  # agents stay at their targets

    for t in range(horizon):
        cells = [at(p, t) for p in paths]
        assert len(cells) == len(set(cells)), f"vertex conflict at time {t}"
        if t:
            moves = {(at(p, t - 1), at(p, t)) for p in paths}
            for a, b in moves:
                assert a == b or (b, a) not in moves, f"swap conflict at time {t}"
    assert session.sum_of_costs == sum(len(p) - 1 for p in paths)


def test_grid_is_heading_free(instance):
    grid = load_map(instance[0])
    graph = _lns_core.RailGraph(grid.height, grid.width, grid_transitions(grid))
    assert sorted(graph.successors(0)) == [1 * 4 + 1, 8 * 4 + 2]


@pytest.mark.parametrize("rule", ["AGENT_BASED", "MAP_BASED", "RANDOM", "ADAPTIVE", "DELAY_BASED"])
def test_original_mode_keeps_only_strictly_better_plans(instance, rule):
    session = _session(*instance, seed=3)
    session.initialize(_lns_core.InitialSolution.PRIORITIZED_PLANNING, 200000)
    _assert_valid_mapf_plan(session)
    request = _lns_core.SegmentRequest()
    request.group_size = 4
    request.neighbourhood = getattr(_lns_core.NeighbourhoodStrategy, rule)
    request.max_iterations = 200
    request.stop_at_zero_delay = False
    result = session.run(request)
    assert result.accepted == len(result.improvements)
    costs = [p.sum_of_costs for p in result.improvements]
    assert costs == sorted(set(costs), reverse=True)
    assert result.iterations == 200
    _assert_valid_mapf_plan(session)


def test_adaptive_weights_move_and_carry_over(instance):
    session = _session(*instance, seed=1)
    session.initialize(_lns_core.InitialSolution.PRIORITIZED_PLANNING, 200000)
    request = _lns_core.SegmentRequest()
    request.group_size = 4
    request.max_iterations = 100
    request.stop_at_zero_delay = False
    session.run(request)
    weights = list(session.adaptive_weights)
    assert weights != [1.0, 1.0, 1.0] and min(weights) > 0
    clone = session.clone()
    assert list(clone.adaptive_weights) == weights


def test_legacy_mode_accepts_equal_cost_plans(instance):
    session = _session(*instance, seed=2)
    session.initialize(
        _lns_core.InitialSolution.PRIORITIZED_PLANNING, 200000, _lns_core.SearchMode.LEGACY
    )
    request = _lns_core.SegmentRequest()
    request.group_size = 4
    request.neighbourhood = _lns_core.NeighbourhoodStrategy.RANDOM
    request.mode = _lns_core.SearchMode.LEGACY
    request.max_iterations = 200
    request.stop_at_zero_delay = False
    result = session.run(request)
    assert result.accepted > len(result.improvements)  # sideways moves are kept
    assert list(session.adaptive_weights) == [1.0, 1.0, 1.0]


def test_solve_movingai_improves_and_reports_lower_bound(instance):
    run = solve_movingai(
        *instance, num_agents=len(TASKS), group_size=4, time_budget_seconds=0.5, seed=0
    )
    assert run.sum_of_distances <= run.final_cost <= run.initial_cost
    assert [c for _, _, c in run.curve] == sorted((c for _, _, c in run.curve), reverse=True)


def test_search_settings_default_to_mapf_lns():
    settings = SearchSettings(group_size=8, time_budget_seconds=1.0)
    assert settings.mode is SearchMode.ORIGINAL
    assert settings.neighbourhood is Neighbourhood.ADAPTIVE
    with pytest.raises(ValueError):
        SearchSettings(group_size=8, time_budget_seconds=1.0, replan_seconds=0.0)


def test_push_and_swap_builds_a_valid_first_plan(instance):
    session = _session(*instance)
    session.initialize(_lns_core.InitialSolution.PUSH_AND_SWAP, 2_000_000)
    _assert_valid_mapf_plan(session)


def test_push_and_swap_solves_a_corridor_swap(tmp_path):
    # Two agents must pass each other in a corridor with one side cell.
    map_path = tmp_path / "corridor.map"
    map_path.write_text("type octile\nheight 2\nwidth 5\nmap\n.....\n@@.@@\n", encoding="utf-8")
    grid = load_map(map_path)
    graph = _lns_core.RailGraph(grid.height, grid.width, grid_transitions(grid))
    agents = []
    for index, (start, goal) in enumerate([(0, 4), (4, 0)]):
        spec = _lns_core.AgentSpec()
        spec.id = index
        spec.status = _lns_core.AgentStatus.ON_MAP
        spec.current_state = start * 4
        spec.target_cell = goal
        agents.append(spec)
    session = _lns_core.LnsSession(graph, agents, 0, 100, 0, stay_at_target=True)
    session.initialize(_lns_core.InitialSolution.PUSH_AND_SWAP, 2_000_000)
    _assert_valid_mapf_plan(session)
    assert [p.states[-1] // 4 for p in session.paths] == [4, 0]


def test_a_plan_made_elsewhere_is_checked_and_kept(instance):
    planned = _session(*instance)
    planned.initialize(_lns_core.InitialSolution.PRIORITIZED_PLANNING, 2_000_000)
    cells = [[state // 4 for state in path.states] for path in planned.paths]
    session = _session(*instance)
    session.initialize_with_plan(cells, 2_000_000)
    assert session.sum_of_costs == planned.sum_of_costs
    _assert_valid_mapf_plan(session)
    broken = [list(c) for c in cells]
    broken[0] = broken[0][:-1] + [broken[0][0]]  # does not end at its target
    with pytest.raises(ValueError):
        _session(*instance).initialize_with_plan(broken, 2_000_000)


def test_solve_movingai_can_start_from_push_and_swap(instance):
    from rail_recovery.core.domain import InitialSolution

    run = solve_movingai(*instance, len(TASKS), 4, 0.5, 0, initial=InitialSolution.PUSH_AND_SWAP)
    assert run.final_cost <= run.initial_cost

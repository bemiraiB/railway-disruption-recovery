"""Tests of the price tables and the two priced searches.

Purpose:
    Check that prices follow the users of a resource, that inserting and
    erasing cancel out, that a head-on meeting is priced once per opposing
    train, and that the interval search finds the same lowest cost as the
    paper's step-by-step search.

Inputs:
    A corridor, an open grid and the golden Flatland problem, with random
    prices from fixed seeds.

Outputs:
    Test pass or fail.

Example:
    pytest tests/adapters/test_prices.py
"""

from __future__ import annotations

import random

import numpy as np
import pytest
from tests.golden_cases import golden_problem
from tests.networks import EAST, WEST, corridor

from rail_recovery import _lns_core as core
from rail_recovery.adapters.lns.conversion import build_rail_graph, to_core_agent
from rail_recovery.adapters.movingai import GridMap, grid_transitions
from rail_recovery.core.domain import TrainStatus

VERTEX, EDGE, TARGET = range(3)
WIDTH = 8


def run_through(columns, heading, start_time=0):
    return core.Path(start_time, [column * 4 + heading for column in columns])


def corridor_agent(handle, start, heading, target):
    agent = core.AgentSpec()
    agent.id = handle
    agent.status = core.AgentStatus.ON_MAP
    agent.current_state = start * 4 + heading
    agent.target_cell = target
    agent.earliest_move_time = 1
    return agent


@pytest.fixture()
def graph():
    return core.RailGraph(1, WIDTH, corridor(WIDTH))


def test_a_free_cell_costs_nothing_and_a_used_one_the_base_price(graph):
    table = core.PriceTable(graph, 0, 1.0, False)
    assert table.move_cost(0, 1, 1) == 0
    path = run_through([2, 1, 0], WEST)
    table.insert(path)
    # Cell 1 is in use at time 1, but the link from 2 is only used in the other direction.
    assert table.move_cost(1, 1, 1) == 1.0
    assert table.move_cost(2, 1, 1) == 2.0  # the cell and the link
    assert table.move_cost(1, 2, 1) == 1.0  # a swap: the link only
    assert table.overloaded() == []
    table.erase(path)
    assert table.move_cost(2, 1, 1) == 0


def test_swaps_and_shared_cells_are_overloads(graph):
    table = core.PriceTable(graph, 0, 1.0, False)
    table.insert(run_through([2, 3], EAST))
    table.insert(run_through([3, 2], WEST))
    assert [kind for kind, _, _ in table.overloaded()] == [EDGE]
    other = run_through([4, 3], WEST)
    table.insert(other)
    assert sorted(kind for kind, _, _ in table.overloaded()) == [VERTEX, EDGE]
    table.erase(other)
    assert [kind for kind, _, _ in table.overloaded()] == [EDGE]


def test_raised_prices_stay_but_only_count_while_the_resource_is_used(graph):
    table = core.PriceTable(graph, 0, 1.0, False)
    path = run_through([2, 1], WEST)
    table.insert(path)
    table.raise_price((VERTEX, 1, 1), 2.5)
    assert table.move_cost(0, 1, 1) == 3.5
    table.scale(2.0)
    assert table.move_cost(0, 1, 1) == 7.0
    table.erase(path)
    assert table.move_cost(0, 1, 1) == 0
    table.insert(path)
    assert table.move_cost(0, 1, 1) == 7.0


def test_erasing_an_unknown_path_is_an_error(graph):
    with pytest.raises(RuntimeError):
        core.PriceTable(graph, 0, 1.0, False).erase(run_through([1, 2], EAST))


def test_a_robot_at_its_target_makes_later_visits_an_overload():
    grid = np.ones((3, 3), dtype=bool)
    graph = core.RailGraph(3, 3, grid_transitions(GridMap(grid)).reshape(-1))
    table = core.PriceTable(graph, 0, 1.0, True)
    table.insert(core.Path(0, [0, 1 * 4]))  # stays on cell 1 from time 1
    table.insert(core.Path(0, [4 * 4, 4 * 4, 4 * 4, 1 * 4, 2 * 4]))  # crosses it at time 3
    assert (TARGET, 1, 0) in table.overloaded()
    assert table.hold_cost(1, 1) == 1.0


def test_a_head_on_meeting_is_priced_once_when_it_starts(graph):
    trains = [corridor_agent(0, 0, EAST, 7), corridor_agent(1, 7, WEST, 0)]
    sections = core.SectionPrices(graph, trains, 1.0, 10.0)
    # Columns 1 to 6 are plain track; the ends are not.
    sections.insert(1, run_through([7, 6, 5, 4, 3, 2, 1, 0], WEST))
    east = [column * 4 + EAST for column in range(WIDTH)]
    assert sections.meeting_cost(0, east[0], east[1], 1) == 1.0  # both are inside from time 1
    assert sections.meeting_cost(0, east[1], east[2], 2) == 0  # already paid
    assert sections.meeting_cost(0, east[0], east[1], 7) == 0  # the other train has left
    sections.insert(0, run_through(range(WIDTH), EAST))
    section = sections.meeting_section(0, 1, 3)
    assert section >= 0
    sections.raise_price(section, 0, 1, 1.0)
    assert sections.meeting_cost(0, east[0], east[1], 1) == 2.0
    # Past the threshold the price is at least the time a train needs for the section.
    sections.raise_price(section, 0, 1, 20.0)
    assert sections.meeting_cost(0, east[0], east[1], 1) == 22.0
    sections.erase(1)
    assert sections.meeting_cost(0, east[0], east[1], 1) == 0


def both_costs(graph, table, sections, agent, index, current_time, horizon):
    costs = []
    for kind in (core.SearchKind.TIME_STEP, core.SearchKind.INTERVAL):
        path, cost = core.find_priced_path(
            graph, table, sections, agent, index, current_time, horizon, kind
        )
        assert len(path) > 0
        costs.append(cost)
    return costs


def random_prices(table, rng):
    overloaded = table.overloaded()
    for resource in rng.sample(overloaded, len(overloaded) // 2):
        table.raise_price(resource, rng.choice([0.5, 1.0, 3.0, 12.0]))


@pytest.mark.sim
@pytest.mark.parametrize("with_sections", [False, True])
def test_both_searches_find_the_same_lowest_cost_for_trains(with_sections):
    pytest.importorskip("flatland")
    problem = golden_problem()
    graph = build_rail_graph(problem.height, problem.width, problem.transitions)
    active = [t for t in problem.trains if t.status is not TrainStatus.DONE]
    agents = [to_core_agent(train) for train in active]
    now = problem.current_time
    checked = 0
    for seed in range(20):
        rng = random.Random(seed)
        table = core.PriceTable(graph, now, 1.0, False)
        sections = core.SectionPrices(graph, agents, 1.0, 10.0) if with_sections else None
        paths = [core.shifted_timetable(agent, now) for agent in agents]
        for index, path in enumerate(paths):
            if index % 2:  # some routes that ignore everybody else
                alone = core.PriceTable(graph, now, 1.0, False)
                kind = core.SearchKind.TIME_STEP
                path, _ = core.find_priced_path(
                    graph, alone, None, agents[index], index, now, problem.horizon, kind
                )
            paths[index] = path
            table.insert(path)
            if sections is not None:
                sections.insert(index, path)
        random_prices(table, rng)
        if sections is not None:
            for a in range(len(agents)):
                for b in range(a):
                    section = sections.meeting_section(a, b, now + rng.randrange(1, 60))
                    if section >= 0:
                        sections.raise_price(section, a, b, rng.choice([0.5, 2.0, 11.0]))
        for index, agent in enumerate(agents):
            table.erase(paths[index])
            if sections is not None:
                sections.erase(index)
            step, interval = both_costs(graph, table, sections, agent, index, now, problem.horizon)
            assert step == interval, (seed, index)
            checked += 1
            table.insert(paths[index])
            if sections is not None:
                sections.insert(index, paths[index])
    assert checked >= 100


@pytest.mark.parametrize("stay", [False, True])
def test_both_searches_find_the_same_lowest_cost_for_robots(stay):
    side = 6
    grid = np.ones((side, side), dtype=bool)
    grid[2, 1:4] = False
    free = [int(cell) for cell in np.flatnonzero(grid)]
    graph = core.RailGraph(side, side, grid_transitions(GridMap(grid)).reshape(-1))
    for seed in range(20):
        rng = random.Random(seed)
        starts, targets = rng.sample(free, 14), rng.sample(free, 14)
        table = core.PriceTable(graph, 0, 1.0, stay)
        agents = []
        for index, (start, target) in enumerate(zip(starts, targets, strict=True)):
            agent = corridor_agent(index, start, 0, target)
            agents.append(agent)
            if index == 0:
                continue
            path, _ = core.find_priced_path(
                graph, table, None, agent, index, 0, 80, core.SearchKind.TIME_STEP
            )
            table.insert(path)
            random_prices(table, rng)
        step, interval = both_costs(graph, table, None, agents[0], 0, 0, 80)
        assert step == interval, seed


def test_forbidding_clashes_gives_the_earliest_free_arrival():
    side, too_dear = 6, 10_000.0  # a price nobody pays while a free way exists
    grid = np.ones((side, side), dtype=bool)
    grid[2, 1:4] = grid[4, 2:5] = False
    free = [int(cell) for cell in np.flatnonzero(grid)]
    graph = core.RailGraph(side, side, grid_transitions(GridMap(grid)))
    found = blocked = 0
    for seed in range(60):
        rng = random.Random(seed)
        starts, targets = rng.sample(free, 16), rng.sample(free, 16)
        agents = [corridor_agent(i, s, 0, t) for i, (s, t) in enumerate(zip(starts, targets))]  # noqa: B905
        table = core.PriceTable(graph, 0, too_dear, False)
        alone = core.PriceTable(graph, 0, 1.0, False)
        for index, agent in enumerate(agents[1:], start=1):
            kind = core.SearchKind.TIME_STEP
            table.insert(core.find_priced_path(graph, alone, None, agent, index, 0, 60, kind)[0])
        for start in free:
            agent = corridor_agent(0, start, 0, targets[0])
            _, cost = core.find_priced_path(
                graph, table, None, agent, 0, 0, 60, core.SearchKind.TIME_STEP
            )
            path, free_cost = core.find_priced_path(
                graph, table, None, agent, 0, 0, 60, core.SearchKind.INTERVAL, forbid_clashes=True
            )
            if cost < too_dear:
                found += 1
                assert free_cost == cost == path.arrival_time
            else:
                blocked += 1
                assert len(path) == 0
    assert found > 100 and blocked > 10

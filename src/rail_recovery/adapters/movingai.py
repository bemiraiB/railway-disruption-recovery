"""Run our C++ MAPF-LNS on classic MovingAI MAPF benchmark instances.

Purpose:
    Read a MovingAI ``.map`` and ``.scen`` file, turn the 4-connected grid into
    our rail graph (every free cell lets an agent leave in any free direction,
    whatever its heading), and run the engine in classic MAPF mode: agents
    start on the map at time 0 and stay at their targets, and the cost is the
    sum of arrival times (sum of costs). This lets us run the very same
    instances as the reference MAPF-LNS program for the parity check.

Inputs:
    Paths to a map and a scenario file, the number of agents, the
    neighbourhood size, a time budget and a seed; optionally the search mode,
    neighbourhood rule and first-plan solver (prioritized planning or PPS).

Outputs:
    A :class:`MovingAiRun` with the first and final sum of costs, the sum of
    shortest-path distances (the lower bound) and the improvement curve.

Example:
    >>> run = solve_movingai("random-32-32-20.map", "random-32-32-20-random-1.scen",
    ...                      num_agents=50, group_size=8, time_budget_seconds=5.0, seed=0)
    >>> run.final_cost <= run.initial_cost
    True
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

import rail_recovery._lns_core as _lns_core
from rail_recovery.adapters.lns.conversion import INITIAL, MODE, NEIGHBOURHOOD
from rail_recovery.core.domain import InitialSolution, Neighbourhood, SearchMode

#: Offsets of Flatland's headings N, E, S, W as (row, column) steps.
_STEPS = ((-1, 0), (0, 1), (1, 0), (0, -1))
_MAX_EXPANSIONS = 2_000_000


@dataclass(frozen=True)
class GridMap:
    """A MovingAI grid: ``free[row, col]`` is True for passable cells."""

    free: NDArray[np.bool_]

    @property
    def height(self) -> int:
        """Number of rows."""
        return int(self.free.shape[0])

    @property
    def width(self) -> int:
        """Number of columns."""
        return int(self.free.shape[1])


@dataclass(frozen=True)
class MovingAiRun:
    """Result of one run: costs and the improvement curve (time, iteration, cost)."""

    initial_cost: int
    final_cost: int
    sum_of_distances: int
    initial_seconds: float
    iterations: int
    curve: tuple[tuple[float, int, int], ...]


def load_map(path: str | Path) -> GridMap:
    """Read a MovingAI map; only ``.`` is passable, as in the reference program."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    height = int(lines[1].split()[1])
    width = int(lines[2].split()[1])
    rows = lines[4 : 4 + height]
    free = np.array([[row[c] == "." for c in range(width)] for row in rows], dtype=bool)
    return GridMap(free)


def load_scenario(path: str | Path, num_agents: int) -> list[tuple[int, int, int, int]]:
    """First ``num_agents`` (start row, start col, goal row, goal col) of a scenario."""
    tasks = []
    for line in Path(path).read_text(encoding="utf-8").splitlines()[1:]:
        fields = line.split("\t") if "\t" in line else line.split()
        if len(fields) < 9:
            continue
        start_col, start_row, goal_col, goal_row = (int(v) for v in fields[4:8])
        tasks.append((start_row, start_col, goal_row, goal_col))
        if len(tasks) == num_agents:
            break
    if len(tasks) < num_agents:
        raise ValueError(f"{path} has only {len(tasks)} agents, {num_agents} requested")
    return tasks


def grid_transitions(grid: GridMap) -> NDArray[np.uint8]:
    """Transition masks of a 4-connected grid: any free neighbour, from any heading."""
    masks = np.zeros((grid.height, grid.width, 4), dtype=np.uint8)
    for row in range(grid.height):
        for col in range(grid.width):
            if not grid.free[row, col]:
                continue
            bits = 0
            for heading, (dr, dc) in enumerate(_STEPS):
                r, c = row + dr, col + dc
                if 0 <= r < grid.height and 0 <= c < grid.width and grid.free[r, c]:
                    bits |= 1 << heading
            masks[row, col, :] = bits
    return masks.reshape(-1)


def solve_movingai(
    map_path: str | Path,
    scenario_path: str | Path,
    num_agents: int,
    group_size: int,
    time_budget_seconds: float,
    seed: int,
    mode: SearchMode = SearchMode.ORIGINAL,
    neighbourhood: Neighbourhood = Neighbourhood.ADAPTIVE,
    initial: InitialSolution = InitialSolution.PRIORITIZED_PLANNING,
    first_plan: list[list[int]] | None = None,
    first_plan_seconds: float = 0.0,
) -> MovingAiRun:
    """Build the first plan (PP by default, or PPS), then run LNS until the budget is spent.

    ``first_plan`` replaces the first-plan solver with a plan made elsewhere (one cell
    list per agent, in scenario order); ``first_plan_seconds`` is the time it took,
    which counts against the budget.
    """
    grid = load_map(map_path)
    graph = _lns_core.RailGraph(grid.height, grid.width, grid_transitions(grid))
    agents = []
    for index, (sr, sc, gr, gc) in enumerate(load_scenario(scenario_path, num_agents)):
        spec = _lns_core.AgentSpec()
        spec.id = index
        spec.status = _lns_core.AgentStatus.ON_MAP
        spec.current_state = (sr * grid.width + sc) * 4  # heading is irrelevant on a grid
        spec.target_cell = gr * grid.width + gc
        spec.earliest_move_time = 0
        agents.append(spec)
    horizon = grid.height * grid.width + num_agents
    session = _lns_core.LnsSession(graph, agents, 0, horizon, seed, stay_at_target=True)
    if first_plan is None:
        session.initialize(INITIAL[initial], _MAX_EXPANSIONS, MODE[mode], time_budget_seconds)
        initial_seconds = session.initial_solution_seconds
    else:
        session.initialize_with_plan(first_plan, _MAX_EXPANSIONS, MODE[mode])
        initial_seconds = first_plan_seconds + session.initial_solution_seconds
    sum_of_distances = sum(session.free_flow)
    initial_cost = session.sum_of_costs
    curve = [(initial_seconds, 0, initial_cost)]
    request = _lns_core.SegmentRequest()
    request.group_size = group_size
    request.neighbourhood = NEIGHBOURHOOD[neighbourhood]
    request.mode = MODE[mode]
    request.max_seconds = time_budget_seconds - initial_seconds
    if mode is SearchMode.ORIGINAL:
        request.replan_seconds = time_budget_seconds / 100.0
    request.stop_at_zero_delay = True
    result = session.run(request)
    offset = initial_seconds - session.initial_solution_seconds  # time spent outside
    curve.extend(
        (p.elapsed_seconds + offset, p.iteration, p.sum_of_costs) for p in result.improvements
    )
    return MovingAiRun(
        initial_cost=initial_cost,
        final_cost=session.sum_of_costs,
        sum_of_distances=sum_of_distances,
        initial_seconds=initial_seconds,
        iterations=session.iterations,
        curve=tuple(curve),
    )

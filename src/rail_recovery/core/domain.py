"""Domain types of a railway replanning problem and its solution.

Purpose:
    Define plain, picklable value types shared by every layer: train states
    and paths, the replanning problem, solver choices (initial solution,
    neighbourhood, replanning order) and the solver's result with its anytime
    curve. The planner works on a directed rail graph whose states are
    ``(cell, heading)`` pairs, encoded as ``cell * 4 + heading`` with
    ``cell = row * width + column``.

Inputs:
    Plain Python values (ints, tuples, a NumPy transition array).

Outputs:
    Frozen dataclasses and enums; no I/O and no dependency on Flatland or the
    compiled core.

Example:
    >>> encode_state(row=2, column=3, heading=1, width=10)
    93
    >>> TrainPath(start_time=4, states=(93, 97)).arrival_time
    5
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any

from numpy.typing import NDArray

NUM_HEADINGS = 4


def encode_state(row: int, column: int, heading: int, width: int) -> int:
    """Encode a grid position and heading as a planner state."""
    return (row * width + column) * NUM_HEADINGS + heading


def decode_state(state: int, width: int) -> tuple[int, int, int]:
    """Decode a planner state into ``(row, column, heading)``."""
    cell, heading = divmod(state, NUM_HEADINGS)
    row, column = divmod(cell, width)
    return row, column, heading


class TrainStatus(enum.Enum):
    """Where a train is at the moment of replanning."""

    OFF_MAP = "off_map"
    ON_MAP = "on_map"
    DONE = "done"


class InitialSolution(enum.Enum):
    """How the solver builds its first feasible plan."""

    PRIORITIZED_PLANNING = "prioritized_planning"
    DELAY_PROPAGATION = "delay_propagation"
    PUSH_AND_SWAP = "push_and_swap"  # classic MAPF grids only (MAPF-LNS "PPS")


class Neighbourhood(enum.Enum):
    """How each LNS iteration chooses the group of trains to replan."""

    RANDOM = "random"
    DELAY_BASED = "delay_based"  # our own rule (used before the MAPF-LNS rules were added)
    AGENT_BASED = "agent_based"  # MAPF-LNS agent-based rule (random walks of a delayed train)
    MAP_BASED = "map_based"  # MAPF-LNS map-based rule (trains at nearby intersections)
    ADAPTIVE = "adaptive"  # MAPF-LNS adaptive LNS over agent-based, map-based and random
    DELAY_WALK = "delay_walk"  # random walks of a train drawn in proportion to its delay


class SearchMode(enum.Enum):
    """Which LNS rules the solver follows.

    ``ORIGINAL`` follows MAPF-LNS (Li et al., IJCAI 2021): keep a group's new
    plan only when strictly cheaper, a per-iteration time limit of a hundredth
    of the budget, and a prioritized first plan from random orders.
    ``LEGACY`` is the project's earlier behaviour (keep a plan that is not
    worse, no per-iteration limit), kept to reproduce earlier results.
    """

    ORIGINAL = "original"
    LEGACY = "legacy"


class ReplanOrder(enum.Enum):
    """Order in which the trains of a group are replanned."""

    RANDOM = "random"
    MOST_DELAYED_FIRST = "most_delayed_first"
    SHORTEST_ROUTE_FIRST = "shortest_route_first"
    AGENT_ID = "agent_id"
    LONGEST_ROUTE_FIRST = "longest_route_first"


@dataclass(frozen=True)
class TrainPath:
    """A train's trajectory: ``states[k]`` is its state at ``start_time + k``.

    The train is off the map before ``start_time`` and leaves the map when it
    reaches its target, at ``arrival_time``.
    """

    start_time: int
    states: tuple[int, ...]

    def __post_init__(self) -> None:
        if not self.states:
            raise ValueError("A TrainPath needs at least one state")

    @property
    def arrival_time(self) -> int:
        """Time step at which the train reaches its target."""
        return self.start_time + len(self.states) - 1

    def state_at(self, time: int) -> int | None:
        """State at ``time``, or ``None`` when the train is not on the map."""
        if time < self.start_time or time > self.arrival_time:
            return None
        return self.states[time - self.start_time]


@dataclass(frozen=True)
class TrainSnapshot:
    """What the planner knows about one train when replanning starts."""

    handle: int
    status: TrainStatus
    target_cell: int
    earliest_move_time: int = 0
    current_state: int = -1
    entry_state: int = -1
    reference_path: TrainPath | None = None
    reference_time: int = -1


@dataclass(frozen=True)
class RepairProblem:
    """A replanning problem: the rail network and every train's situation."""

    height: int
    width: int
    transitions: NDArray[Any] = field(repr=False, compare=False)
    current_time: int
    horizon: int
    trains: tuple[TrainSnapshot, ...]

    @property
    def num_active_trains(self) -> int:
        """Number of trains that have not reached their target yet."""
        return sum(train.status is not TrainStatus.DONE for train in self.trains)


@dataclass(frozen=True)
class AnytimePoint:
    """The incumbent solution's total delay after ``elapsed_seconds``."""

    elapsed_seconds: float
    iteration: int
    total_delay: int


@dataclass(frozen=True)
class RepairResult:
    """Outcome of a solver run."""

    success: bool
    message: str
    curve: tuple[AnytimePoint, ...]
    iterations: int
    accepted_iterations: int
    failed_iterations: int
    runtime_seconds: float
    initial_solution_seconds: float
    initial_delay: int
    final_delay: int
    paths: tuple[TrainPath | None, ...]
    free_flow_arrivals: tuple[int | None, ...]

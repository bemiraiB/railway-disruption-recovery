"""Flatland 3 environment construction and conversion to planner inputs.

All trains run at speed 1 (Flatland's default), so a train moves at most one
cell per time step and the planner's unit time step matches Flatland's.

Purpose:
    Build seeded Flatland 3 environments and convert their rail layout and train
    positions into planner inputs (transition masks, state codes, movement actions).

Inputs:
    Environment and malfunction configs and a seed; Flatland positions and headings.

Outputs:
    A paused ``RailEnv``, ``height * width * 4`` transition masks, planner state codes
    and Flatland actions.

Example:
    >>> env = build_rail_env(config.environment, config.malfunctions, seed=1)
    >>> masks = transition_masks(env)
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from flatland.core.env_observation_builder import DummyObservationBuilder
from flatland.envs.line_generators import sparse_line_generator
from flatland.envs.malfunction_generators import MalfunctionParameters, ParamMalfunctionGen
from flatland.envs.rail_env import RailEnv
from flatland.envs.rail_env_action import RailEnvActions
from flatland.envs.rail_generators import sparse_rail_generator
from numpy.typing import NDArray

from rail_recovery.core.domain import NUM_HEADINGS, decode_state, encode_state

if TYPE_CHECKING:
    from rail_recovery.adapters.flatland.scenarios import EnvironmentConfig, MalfunctionConfig


def build_rail_env(
    environment: EnvironmentConfig, malfunctions: MalfunctionConfig, seed: int
) -> RailEnv:
    """Create and reset a Flatland 3 environment.

    The rail layout, the timetable and the malfunction process are all seeded
    with ``seed``, so the same seed always gives the same scenario.
    """
    env = RailEnv(
        width=environment.width,
        height=environment.height,
        number_of_agents=environment.number_of_agents,
        rail_generator=sparse_rail_generator(
            max_num_cities=environment.max_num_cities,
            grid_mode=environment.grid_mode,
            max_rails_between_cities=environment.max_rails_between_cities,
            max_rail_pairs_in_city=environment.max_rail_pairs_in_city,
            seed=seed,
        ),
        line_generator=sparse_line_generator(seed=seed),
        malfunction_generator=ParamMalfunctionGen(
            MalfunctionParameters(
                malfunction_rate=malfunctions.malfunction_rate,
                min_duration=malfunctions.min_duration,
                max_duration=malfunctions.max_duration,
            )
        ),
        obs_builder_object=DummyObservationBuilder(),
        remove_agents_at_target=True,
        random_seed=seed,
    )
    env.reset(random_seed=seed)
    if any(agent.speed_counter.speed != 1.0 for agent in env.agents):
        raise ValueError("Only trains with speed 1.0 are supported")
    return env


def transition_masks(env: RailEnv) -> NDArray[Any]:
    """Return the allowed moves of every ``(cell, heading)`` as 4-bit masks.

    Entry ``encode_state(row, column, heading, width)`` has bit ``d`` set when a
    train in that cell facing ``heading`` may leave in direction ``d``.
    """
    masks = np.zeros(env.height * env.width * NUM_HEADINGS, dtype=np.uint8)
    for row in range(env.height):
        for column in range(env.width):
            if env.rail.grid[row, column] == 0:
                continue
            for heading in range(NUM_HEADINGS):
                allowed = env.rail.get_transitions(row, column, heading)
                mask = 0
                for direction, is_allowed in enumerate(allowed):
                    if is_allowed:
                        mask |= 1 << direction
                masks[encode_state(row, column, heading, env.width)] = mask
    return masks


def position_state(position: tuple[int, int], heading: int, width: int) -> int:
    """Planner state of a train at ``position`` facing ``heading``."""
    return encode_state(int(position[0]), int(position[1]), int(heading), width)


def cell_index(position: tuple[int, int], width: int) -> int:
    """Index of the cell at ``position``."""
    return int(position[0]) * width + int(position[1])


def movement_action(
    current: int, following: int, masks: NDArray[Any], width: int
) -> RailEnvActions:
    """Flatland action that moves a train from state ``current`` to ``following``.

    Raises:
        ValueError: If the move is not allowed by the rail network.
    """
    row, column, heading = decode_state(current, width)
    next_row, next_column, next_heading = decode_state(following, width)
    expected = {
        0: (row - 1, column),
        1: (row, column + 1),
        2: (row + 1, column),
        3: (row, column - 1),
    }
    mask = int(masks[current])
    if not mask & (1 << next_heading) or expected[next_heading] != (next_row, next_column):
        raise ValueError(f"Move from state {current} to state {following} is not on the rail")
    if bin(mask).count("1") == 1 or next_heading == heading:
        return RailEnvActions.MOVE_FORWARD
    if next_heading == (heading - 1) % NUM_HEADINGS:
        return RailEnvActions.MOVE_LEFT
    if next_heading == (heading + 1) % NUM_HEADINGS:
        return RailEnvActions.MOVE_RIGHT
    raise ValueError(f"No Flatland action turns a train from heading {heading} to {next_heading}")

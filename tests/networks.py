"""Small hand-made rail networks shared by the planner tests.

Purpose:
    Build tiny transition maps (a corridor and a one-way ring) so solver
    tests run in milliseconds without Flatland.

Inputs:
    The corridor length; the ring has a fixed 3 x 3 shape.

Outputs:
    ``uint8`` arrays of ``height * width * 4`` transition bitmasks, in the
    layout ``rail_recovery`` expects.

Example:
    >>> masks = corridor(6)
    >>> masks.shape
    (24,)
"""

import numpy as np

from rail_recovery.core.domain import encode_state

NORTH, EAST, SOUTH, WEST = range(4)
_STEP_HEADING = {(0, 1): EAST, (1, 0): SOUTH, (0, -1): WEST, (-1, 0): NORTH}


def corridor(length: int) -> np.ndarray:
    """A 1 x length east-west double-direction track with dead ends at both ends."""
    width = length
    masks = np.zeros(width * 4, dtype=np.uint8)
    for column in range(width):
        east = encode_state(0, column, EAST, width)
        west = encode_state(0, column, WEST, width)
        masks[east] = 1 << EAST if column < width - 1 else 1 << WEST
        masks[west] = 1 << WEST if column > 0 else 1 << EAST
    return masks


def ring() -> np.ndarray:
    """A 3 x 3 one-way loop clockwise around the centre cell."""
    width = 3
    masks = np.zeros(9 * 4, dtype=np.uint8)
    loop = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
    for index, (row, column) in enumerate(loop):
        next_row, next_column = loop[(index + 1) % len(loop)]
        previous_row, previous_column = loop[index - 1]
        heading = _STEP_HEADING[(next_row - row, next_column - column)]
        incoming = _STEP_HEADING[(row - previous_row, column - previous_column)]
        masks[encode_state(row, column, incoming, width)] = 1 << heading
    return masks

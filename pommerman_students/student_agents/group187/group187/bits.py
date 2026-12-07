"""13x13 padded int bitboards over the 11x11 board.

Cell (r, c) is bit (r + 1) * 13 + (c + 1); the padding ring is never set in
masks, so shifting by one column or row cannot wrap onto the board.
"""

import numpy as np

W = 13
SIZE = 11
INSIDE = 0
for _r in range(SIZE):
    for _c in range(SIZE):
        INSIDE |= 1 << ((_r + 1) * W + _c + 1)

BIT = [[1 << ((r + 1) * W + c + 1) for c in range(SIZE)] for r in range(SIZE)]
CELL_OF_INDEX = {(r + 1) * W + c + 1: (r, c) for r in range(SIZE) for c in range(SIZE)}


def bit(pos: tuple[int, int]) -> int:
    return BIT[pos[0]][pos[1]]


def nb(m: int) -> int:
    """Cells orthogonally adjacent to any cell of m."""
    return ((m << 1) | (m >> 1) | (m << W) | (m >> W)) & INSIDE


def from_bool(cond: np.ndarray) -> int:
    padded = np.zeros((W, W), dtype=bool)
    padded[1 : SIZE + 1, 1 : SIZE + 1] = cond
    return int.from_bytes(np.packbits(padded.ravel(), bitorder="little").tobytes(), "little")


def cells(m: int) -> list[tuple[int, int]]:
    out = []
    while m:
        low = m & -m
        out.append(CELL_OF_INDEX[low.bit_length() - 1])
        m ^= low
    return out

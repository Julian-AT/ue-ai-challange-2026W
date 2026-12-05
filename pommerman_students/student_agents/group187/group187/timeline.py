"""Agent-free bomb and flame timeline.

Runs ForwardModel.step with both agents dead, so explosions, chains, rolling
bombs and wood destruction follow the engine exactly. Index t is the state
after t steps; t = 0 is the input state. An agent standing on a cell of
`lethal[t]` after step t dies.
"""

from dataclasses import dataclass

import numpy as np
from pommerman import characters
from pommerman.forward_model import ForwardModel

from . import bits
from .sim import FFA, SimState

RIGID, WOOD, BOMB, FLAMES = 1, 2, 3, 4
POWERUP_LO, POWERUP_HI = 6, 8
AGENT_LO = 10


@dataclass(frozen=True)
class Timeline:
    lethal: tuple[int, ...]
    blocked: tuple[int, ...]
    wood: tuple[int, ...]
    powerups: tuple[int, ...]

    @property
    def horizon(self) -> int:
        return len(self.lethal) - 1


def _masks(board: np.ndarray) -> tuple[int, int, int, int]:
    wood = board == WOOD
    blocked = wood | (board == RIGID) | (board == BOMB)
    powerups = (board >= POWERUP_LO) & (board <= POWERUP_HI)
    return (
        bits.from_bool(board == FLAMES),
        bits.from_bool(blocked),
        bits.from_bool(wood),
        bits.from_bool(powerups),
    )


def key(s: SimState) -> tuple:
    board = s.board.copy()
    board[board >= AGENT_LO] = 0
    return (
        board.tobytes(),
        tuple((b.position, b.life, b.blast_strength, b.moving_direction) for b in s.bombs),
        tuple((f.position, f.life) for f in s.flames),
    )


def build_timeline(s: SimState, horizon: int) -> Timeline:
    board = s.board.copy()
    board[board >= AGENT_LO] = 0
    for b in s.bombs:
        board[b.position] = BOMB
    owners = [characters.Bomber(0, FFA), characters.Bomber(1, FFA)]
    for o in owners:
        o.is_alive = False
    bombs = [
        characters.Bomb(
            owners[b.bomber.agent_id], b.position, b.life, b.blast_strength, b.moving_direction
        )
        for b in s.bombs
    ]
    flames = [characters.Flame(f.position, f.life) for f in s.flames]
    rows = [_masks(board)]
    for _ in range(horizon):
        if not bombs and not flames:
            rows.extend([rows[-1]] * (horizon + 1 - len(rows)))
            break
        board, _, bombs, _, flames = ForwardModel.step([0, 0], board, owners, bombs, {}, flames)
        rows.append(_masks(board))
    lethal, blocked, wood, powerups = zip(*rows, strict=True)
    return Timeline(lethal, blocked, wood, powerups)


class TimelineCache:
    """Per-decision cache; children that share bombs and flames share a timeline."""

    def __init__(self, horizon: int) -> None:
        self.horizon = horizon
        self._cache: dict[tuple, Timeline] = {}

    def get(self, s: SimState) -> Timeline:
        k = key(s)
        tl = self._cache.get(k)
        if tl is None:
            tl = build_timeline(s, self.horizon)
            self._cache[k] = tl
        return tl

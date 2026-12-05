"""Agent-free bomb and flame timeline.

Steps the exact simulator with both agents dead, so explosions, chains,
rolling bombs and wood destruction follow the engine. Index t is the state
after t steps; t = 0 is the input state. An agent standing on a cell of
`lethal[t]` after step t dies.
"""

from dataclasses import dataclass

from . import bits, fastsim
from .fastsim import Agent, Bomb, Flame, State

RIGID, WOOD, BOMB, FLAMES = 1, 2, 3, 4
POWERUP_LO, POWERUP_HI = 6, 8
AGENT_LO = 10
_BIT = [bits.BIT[k // 11][k % 11] for k in range(121)]


@dataclass(frozen=True)
class Timeline:
    lethal: tuple[int, ...]
    blocked: tuple[int, ...]
    wood: tuple[int, ...]
    powerups: tuple[int, ...]

    @property
    def horizon(self) -> int:
        return len(self.lethal) - 1


def _masks(board: list[int]) -> tuple[int, int, int, int]:
    lethal = blocked = wood = powerups = 0
    for k, v in enumerate(board):
        if v == 0 or v >= AGENT_LO:
            continue
        b = _BIT[k]
        if v == FLAMES:
            lethal |= b
        elif v == WOOD:
            wood |= b
            blocked |= b
        elif v in (RIGID, BOMB):
            blocked |= b
        elif POWERUP_LO <= v <= POWERUP_HI:
            powerups |= b
    return lethal, blocked, wood, powerups


def _agent_free_board(s: State) -> list[int]:
    board = s.board[:]
    for a in s.agents:
        if a.alive:
            k = a.pos[0] * 11 + a.pos[1]
            if board[k] >= AGENT_LO:
                board[k] = 0
    for b in s.bombs:
        board[b.pos[0] * 11 + b.pos[1]] = BOMB
    return board


def key(s: State) -> tuple:
    return (
        tuple(_agent_free_board(s)),
        tuple((b.pos, b.life, b.strength, b.direction) for b in s.bombs),
        tuple((f.pos, f.life) for f in s.flames),
    )


def build_timeline(s: State, horizon: int) -> Timeline:
    board = _agent_free_board(s)
    owners = [Agent(0, (-1, -1), 0, 2, False, False), Agent(1, (-1, -1), 0, 2, False, False)]
    bombs = [Bomb(owners[b.owner.id], b.pos, b.life, b.strength, b.direction) for b in s.bombs]
    state = State(board, owners, bombs, [Flame(f.pos, f.life) for f in s.flames])
    rows = [_masks(board)]
    for _ in range(horizon):
        if not state.bombs and not state.flames:
            rows.extend([rows[-1]] * (horizon + 1 - len(rows)))
            break
        state = fastsim.step(state, [0, 0])
        rows.append(_masks(state.board))
    lethal, blocked, wood, powerups = zip(*rows, strict=True)
    return Timeline(lethal, blocked, wood, powerups)


class TimelineCache:
    """Per-decision cache; children that share bombs and flames share a timeline."""

    def __init__(self, horizon: int) -> None:
        self.horizon = horizon
        self._cache: dict[tuple, Timeline] = {}

    def get(self, s: State) -> Timeline:
        k = key(s)
        tl = self._cache.get(k)
        if tl is None:
            tl = build_timeline(s, self.horizon)
            self._cache[k] = tl
        return tl

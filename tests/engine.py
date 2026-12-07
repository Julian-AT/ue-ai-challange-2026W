"""Engine-side states for differential tests, independent of the agent's simulator."""

from dataclasses import dataclass

import numpy as np
from pommerman import characters, constants
from pommerman.forward_model import ForwardModel

from group187 import bits, fastsim

FFA = constants.GameType.FFA
ACTIONS = tuple(constants.Action)


@dataclass
class EngineState:
    board: np.ndarray
    agents: list[characters.Bomber]
    bombs: list[characters.Bomb]
    flames: list[characters.Flame]


def clone(s: EngineState) -> EngineState:
    agents = []
    mapping = {}
    for a in s.agents:
        copy = characters.Bomber.__new__(characters.Bomber)
        copy.__dict__.update(a.__dict__)
        agents.append(copy)
        mapping[id(a)] = copy
    bombs = []
    for b in s.bombs:
        copy = characters.Bomb.__new__(characters.Bomb)
        copy.__dict__.update(b.__dict__)
        copy.bomber = mapping.get(id(b.bomber), b.bomber)
        bombs.append(copy)
    flames = [characters.Flame(f.position, f.life) for f in s.flames]
    return EngineState(s.board.copy(), agents, bombs, flames)


def step(s: EngineState, actions: list[int]) -> EngineState:
    c = clone(s)
    board, agents, bombs, _, flames = ForwardModel.step(
        actions, c.board, c.agents, c.bombs, {}, c.flames
    )
    return EngineState(board, agents, bombs, flames)


def to_engine(s: fastsim.State) -> EngineState:
    agents = []
    for a in s.agents:
        bomber = characters.Bomber(a.id, FFA)
        bomber.position = a.pos
        bomber.ammo, bomber.blast_strength, bomber.can_kick = a.ammo, a.strength, a.kick
        bomber.is_alive = a.alive
        agents.append(bomber)
    bombs = [
        characters.Bomb(
            agents[b.owner.id],
            b.pos,
            b.life,
            b.strength,
            ACTIONS[b.direction] if b.direction else None,
        )
        for b in s.bombs
    ]
    flames = [characters.Flame(f.pos, f.life) for f in s.flames]
    board = np.array(s.board, dtype=np.uint8).reshape(11, 11)
    return EngineState(board, agents, bombs, flames)


def to_lean(s: EngineState) -> fastsim.State:
    agents = [
        fastsim.Agent(a.agent_id, a.position, a.ammo, a.blast_strength, a.can_kick, a.is_alive)
        for a in s.agents
    ]
    bombs = [
        fastsim.Bomb(
            agents[b.bomber.agent_id],
            b.position,
            b.life,
            b.blast_strength,
            b.moving_direction.value if b.moving_direction is not None else 0,
        )
        for b in s.bombs
    ]
    flames = [fastsim.Flame(f.position, f.life) for f in s.flames]
    return fastsim.State([int(v) for v in s.board.ravel()], agents, bombs, flames)


def signature_engine(s: EngineState) -> tuple:
    return (
        tuple(int(v) for v in s.board.ravel()),
        tuple((a.position, a.ammo, a.blast_strength, a.can_kick, a.is_alive) for a in s.agents),
        sorted(
            (
                b.position,
                b.life,
                b.blast_strength,
                b.moving_direction.value if b.moving_direction is not None else 0,
                b.bomber.agent_id,
            )
            for b in s.bombs
        ),
        sorted((f.position, f.life) for f in s.flames),
    )


def signature_lean(s: fastsim.State) -> tuple:
    return (
        tuple(s.board),
        tuple((a.pos, a.ammo, a.strength, a.kick, a.alive) for a in s.agents),
        sorted((b.pos, b.life, b.strength, b.direction, b.owner.id) for b in s.bombs),
        sorted((f.pos, f.life) for f in s.flames),
    )


def engine_timeline(s: EngineState, horizon: int) -> tuple[list[int], list[int], list[int]]:
    """Lethal, blocked and wood masks per step, agents removed, stepped by the engine."""
    c = clone(s)
    for a in c.agents:
        if a.is_alive and c.board[a.position] >= 10:
            c.board[a.position] = 0
        a.is_alive = False
    for b in c.bombs:
        c.board[b.position] = 3
    lethal, blocked, wood = [], [], []
    for t in range(horizon + 1):
        if t:
            c = step(c, [0, 0])
        board = c.board
        lethal.append(bits.from_bool(board == 4))
        blocked.append(bits.from_bool((board == 1) | (board == 2) | (board == 3)))
        wood.append(bits.from_bool(board == 2))
    return lethal, blocked, wood

"""ForwardModel states built from observations, cloned before every step.

Hidden items are never simulated (`items` is always empty); wood burns to
passage and item value comes from the tracker's belief instead.
"""

from dataclasses import dataclass

import numpy as np
from pommerman import characters, constants
from pommerman.forward_model import ForwardModel

from .obs import View
from .tracker import ME, OPP, Tracker

FFA = constants.GameType.FFA
ACTIONS = tuple(constants.Action)


@dataclass
class SimState:
    board: np.ndarray
    agents: list[characters.Bomber]
    bombs: list[characters.Bomb]
    flames: list[characters.Flame]


def _bomber(agent_id: int) -> characters.Bomber:
    return characters.Bomber(agent_id, FFA)


def build(view: View, tracker: Tracker) -> SimState:
    """Opponent stats are the tracker's expected values."""
    agents = [_bomber(0), _bomber(1)]
    me, opp = agents[view.me], agents[view.opp]
    me.position, me.ammo, me.blast_strength, me.can_kick = (
        view.pos,
        view.ammo,
        view.strength,
        view.can_kick,
    )
    strength, capacity, kick = tracker.opp_estimate(view.board)
    opp.is_alive = view.opp_pos is not None
    opp.position = view.opp_pos if view.opp_pos is not None else (-1, -1)
    opp.ammo = max(0, capacity - tracker.opp_bombs_alive())
    opp.blast_strength, opp.can_kick = strength, kick
    by_owner = {ME: me, OPP: opp}
    bombs = [
        characters.Bomb(
            by_owner.get(tracker.owner(b.pos), opp),
            b.pos,
            b.life,
            b.strength,
            ACTIONS[b.direction] if b.direction else None,
        )
        for b in view.bombs
    ]
    flames = [characters.Flame(pos, life - 1) for pos, life in view.flames]
    return SimState(view.board.copy(), agents, bombs, flames)


def clone(s: SimState) -> SimState:
    agents = []
    mapping: dict[int, characters.Bomber] = {}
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
    return SimState(s.board.copy(), agents, bombs, flames)


def step(s: SimState, actions: list[int]) -> SimState:
    c = clone(s)
    board, agents, bombs, _, flames = ForwardModel.step(
        actions, c.board, c.agents, c.bombs, {}, c.flames
    )
    return SimState(board, agents, bombs, flames)

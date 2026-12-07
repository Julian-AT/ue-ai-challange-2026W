"""Search states built from observations.

Stepping uses `fastsim`, an exact port of ForwardModel.step. Hidden items
are never simulated; wood burns to passage and item value comes from the
tracker's belief instead.
"""

from . import fastsim
from .fastsim import Agent, Bomb, Flame, State
from .obs import View
from .tracker import ME, OPP, Tracker

step = fastsim.step


def build(view: View, tracker: Tracker, opp_stats: str = "expected") -> State:
    """Opponent stats are the tracker's estimate (`Tracker.opp_estimate`)."""
    strength, capacity, kick = tracker.opp_estimate(view.board, opp_stats)
    me = Agent(view.me, view.pos, view.ammo, view.strength, view.can_kick, True)
    opp = Agent(
        view.opp,
        view.opp_pos if view.opp_pos is not None else (-1, -1),
        max(0, capacity - tracker.opp_bombs_alive()),
        strength,
        kick,
        view.opp_pos is not None,
    )
    agents = [me, opp] if view.me == 0 else [opp, me]
    by_owner = {ME: me, OPP: opp}
    bombs = [
        Bomb(by_owner.get(tracker.owner(b.pos), opp), b.pos, b.life, b.strength, b.direction)
        for b in view.bombs
    ]
    flames = [Flame(pos, life - 1) for pos, life in view.flames]
    return State(view.board.ravel().tolist(), agents, bombs, flames)

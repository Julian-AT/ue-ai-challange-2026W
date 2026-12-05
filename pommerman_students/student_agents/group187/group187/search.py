"""Layer A: every own action against every opponent reply, one exact step.

Each joint child is scored by survivability on its agent-free timeline and
by goal pull. Own actions are first filtered into safety tiers by their
worst opponent reply; the root rule `(1 - beta) * min + beta * mean` then
picks within the best tier. Deterministic: ties go to the earlier action.
"""

import time
from dataclasses import dataclass, field

from . import bits, planner, sim
from .obs import View
from .params import Params
from .safety import survivability
from .timeline import Timeline, TimelineCache
from .tracker import Tracker

STOP, UP, DOWN, LEFT, RIGHT, BOMB = range(6)
ORDER = (STOP, UP, DOWN, LEFT, RIGHT, BOMB)
_DELTA = {UP: (-1, 0), DOWN: (1, 0), LEFT: (0, -1), RIGHT: (0, 1)}
RIGID, WOOD, BOMB_CELL = 1, 2, 3


class Deadline:
    def __init__(self, start: float, p: Params) -> None:
        self._soft = start + p.soft_ms / 1000 / p.time_scale
        self._hard = start + p.hard_ms / 1000 / p.time_scale

    def soft(self) -> bool:
        return time.perf_counter() > self._soft

    def hard(self) -> bool:
        return time.perf_counter() > self._hard


def candidate_actions(
    board, pos: tuple[int, int], ammo: int, can_kick: bool, bomb_cells: set
) -> list[int]:
    """Actions that differ from Stop for an agent acting alone."""
    out = [STOP]
    for a in (UP, DOWN, LEFT, RIGHT):
        dr, dc = _DELTA[a]
        r, c = pos[0] + dr, pos[1] + dc
        if not (0 <= r < 11 and 0 <= c < 11):
            continue
        cell = board[r][c]
        if cell in (RIGID, WOOD) or ((r, c) in bomb_cells and not can_kick):
            continue
        out.append(a)
    if ammo > 0 and pos not in bomb_cells:
        out.append(BOMB)
    return out


@dataclass
class Cell:
    q: float
    s_me: int
    alive: bool


@dataclass
class Matrix:
    mine: list[int]
    theirs: list[int]
    cells: dict[tuple[int, int], Cell] = field(default_factory=dict)


def _terminal(me_alive: bool, opp_alive: bool, opp_existed: bool, p: Params) -> float | None:
    if not me_alive:
        return p.double_death if opp_existed and not opp_alive else -p.lam
    if opp_existed and not opp_alive:
        return p.win
    return None


class Searcher:
    def __init__(self, view: View, tracker: Tracker, p: Params, deadline: Deadline) -> None:
        self.view = view
        self.p = p
        self.deadline = deadline
        self.me, self.opp = view.me, view.opp
        self.root = sim.build(view, tracker)
        self.cache = TimelineCache(p.horizon)
        self.root_tl = self.cache.get(self.root)
        self.p_item = tracker.p_item(view.board)
        self.wood_ever = tracker.wood_ever
        self.targets = planner.goals(
            view.board,
            self.root_tl,
            view.ammo,
            view.strength,
            view.can_kick,
            self.p_item,
            self.wood_ever,
            p,
        )
        self._after_bomb: dict[int, float] | None = None
        self._pull: dict[tuple, float] = {}

    def _targets_after_own_bomb(self, child: sim.SimState, tl: Timeline) -> dict[int, float]:
        if self._after_bomb is None:
            v = self.view
            self._after_bomb = planner.goals(
                child.board,
                tl,
                max(0, v.ammo - 1),
                v.strength,
                v.can_kick,
                self.p_item,
                self.wood_ever,
                self.p,
            )
        return self._after_bomb

    def _goal_value(self, a: int, child: sim.SimState, tl: Timeline, me_bit: int) -> float:
        bombed = a == BOMB
        k = (id(tl), me_bit, bombed)
        cached = self._pull.get(k)
        if cached is not None:
            return cached
        if bombed:
            rows = self.view.board.tolist()
            doomed = self.root_tl.wood[0] & ~self.root_tl.wood[-1]
            realized = planner.bomb_spot_value(
                rows, self.view.pos, self.view.strength, doomed, self.p_item, self.p
            )
            targets = self._targets_after_own_bomb(child, tl)
            value = realized + planner.pull(tl, me_bit, targets, self.p.gamma)
        else:
            value = planner.pull(tl, me_bit, self.targets, self.p.gamma)
        self._pull[k] = value
        return value

    def evaluate(self, a: int, b: int) -> Cell:
        p = self.p
        actions = [0, 0]
        actions[self.me], actions[self.opp] = a, b
        child = sim.step(self.root, actions)
        me_agent, opp_agent = child.agents[self.me], child.agents[self.opp]
        opp_existed = self.view.opp_pos is not None
        terminal = _terminal(me_agent.is_alive, opp_agent.is_alive, opp_existed, p)
        if terminal is not None:
            return Cell(terminal, 0 if not me_agent.is_alive else 10**6, me_agent.is_alive)
        tl = self.cache.get(child)
        me_bit = bits.bit(me_agent.position)
        opp_bit = bits.bit(opp_agent.position) if opp_agent.is_alive else 0
        s_me = survivability(tl, me_bit, opp_bit, p.k_defend)
        q = p.goal_scale * self._goal_value(a, child, tl, me_bit)
        q += p.room_weight * min(s_me, p.room_cap) / p.room_cap
        if opp_bit and (p.trap_weight or p.kill_value):
            s_opp = survivability(tl, opp_bit, me_bit, p.k_attack)
            if s_opp == 0:
                q += p.kill_value
            else:
                q -= p.trap_weight * min(s_opp, p.room_cap) / p.room_cap
        return Cell(q, s_me, True)

    def matrix(self) -> Matrix:
        v = self.view
        rows = v.board.tolist()
        bomb_cells = {b.pos for b in v.bombs}
        mine = candidate_actions(rows, v.pos, v.ammo, v.can_kick, bomb_cells)
        if v.opp_pos is None:
            theirs = [STOP]
        else:
            opp = self.root.agents[self.opp]
            theirs = candidate_actions(rows, v.opp_pos, opp.ammo, opp.can_kick, bomb_cells)
        m = Matrix(mine, theirs)
        for a in mine:
            if m.cells and self.deadline.soft():
                break
            for b in theirs:
                m.cells[(a, b)] = self.evaluate(a, b)
        return m

    def relaxed_survivability(self, a: int, b: int) -> int:
        """Survivability ignoring the opponent's body, for the fallback ladder."""
        actions = [0, 0]
        actions[self.me], actions[self.opp] = a, b
        child = sim.step(self.root, actions)
        agent = child.agents[self.me]
        if not agent.is_alive:
            return 0
        return survivability(self.cache.get(child), bits.bit(agent.position), 0, 0)


def choose(m: Matrix, p: Params, searcher: Searcher | None = None) -> int:
    evaluated = [a for a in m.mine if all((a, b) in m.cells for b in m.theirs)]
    if not evaluated:
        return STOP
    worst = {a: min(m.cells[(a, b)].s_me for b in m.theirs) for a in evaluated}

    def tier(a: int) -> int:
        if worst[a] >= p.theta:
            return 2
        return 1 if worst[a] > 0 else 0

    best = max(tier(a) for a in evaluated)
    pool = [a for a in evaluated if tier(a) == best]
    if best == 0 and searcher is not None:
        pool = _fallback(evaluated, m, searcher)

    def score(a: int) -> float:
        qs = [m.cells[(a, b)].q for b in m.theirs]
        return (1 - p.beta) * min(qs) + p.beta * sum(qs) / len(qs)

    pool.sort(key=ORDER.index)
    return max(pool, key=score)


def _fallback(evaluated: list[int], m: Matrix, searcher: Searcher) -> list[int]:
    """No action survives every reply: prefer surviving if the opponent does not
    block us, then the most surviving replies."""
    relaxed = {a: min(searcher.relaxed_survivability(a, b) for b in m.theirs) for a in evaluated}
    top = max(relaxed.values())
    if top > 0:
        floor = searcher.p.theta if top >= searcher.p.theta else 1
        return [a for a in evaluated if relaxed[a] >= floor]
    surviving = {a: sum(m.cells[(a, b)].s_me > 0 for b in m.theirs) for a in evaluated}
    most = max(surviving.values())
    return [a for a in evaluated if surviving[a] == most]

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
    children: dict[tuple[int, int], sim.SimState] = field(default_factory=dict)


@dataclass(frozen=True)
class Deep:
    """Depth-2 result for one own action: worst-case survivability after
    their reply, our best follow-up and their second reply; and whether that
    line forces the opponent's death while we keep room."""

    s_me: int
    kill: bool


WIN_ROOM = 10**6


class _DeadlineError(Exception):
    """The soft deadline passed during Layer B."""


def _forces(leaf: tuple[int, Timeline | None, int], theta: int) -> bool:
    """We keep full room and the opponent is dead or cannot outlive the bombs."""
    s, tl, opp_bit = leaf
    if s < theta:
        return False
    return tl is None or survivability(tl, opp_bit, 0, 0) == 0


def _kill_order(mine: list[int], pos: tuple[int, int], bomb_cells: set) -> list[int]:
    """All follow-ups, bombs and kicks first: they are the usual way to doom
    the opponent, though blocking its escape with our body also works."""

    def likely(a: int) -> bool:
        if a == BOMB:
            return True
        if a not in _DELTA:
            return False
        dr, dc = _DELTA[a]
        return (pos[0] + dr, pos[1] + dc) in bomb_cells

    return sorted(mine, key=lambda a: not likely(a))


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
        farming = max(self.targets.values(), default=0.0) >= p.farm_floor
        self.hunting = tracker.step >= p.hunt_start or not farming
        self.trap_weight = p.trap_weight * (p.hunt_trap_boost if self.hunting else 1.0)
        self._approach = self._approach_targets(view.opp_pos) if self.hunting else {}
        _merge(self.targets, self._approach)
        self._after_bomb: dict[int, float] | None = None
        self._pull: dict[tuple, float] = {}

    def _approach_targets(self, opp_pos: tuple[int, int] | None) -> dict[int, float]:
        """Cells within two steps of the opponent, a goal while hunting."""
        if opp_pos is None or self.p.approach_value <= 0:
            return {}
        near = bits.nb(bits.bit(opp_pos))
        near |= bits.nb(near)
        near &= ~self.root_tl.blocked[0] & ~bits.bit(opp_pos)
        return {bits.BIT[r][c]: self.p.approach_value for r, c in bits.cells(near)}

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
            _merge(self._after_bomb, self._approach)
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

    def _joint(self, mine: int, theirs: int) -> list[int]:
        actions = [0, 0]
        actions[self.me], actions[self.opp] = mine, theirs
        return actions

    def evaluate(self, a: int, b: int, children: dict | None = None) -> Cell:
        p = self.p
        child = sim.step(self.root, self._joint(a, b))
        me_agent, opp_agent = child.agents[self.me], child.agents[self.opp]
        opp_existed = self.view.opp_pos is not None
        terminal = _terminal(me_agent.is_alive, opp_agent.is_alive, opp_existed, p)
        if terminal is not None:
            return Cell(terminal, 0 if not me_agent.is_alive else WIN_ROOM, me_agent.is_alive)
        if children is not None:
            children[(a, b)] = child
        tl = self.cache.get(child)
        me_bit = bits.bit(me_agent.position)
        opp_bit = bits.bit(opp_agent.position) if opp_agent.is_alive else 0
        s_me = survivability(tl, me_bit, opp_bit, p.k_defend)
        q = p.goal_scale * self._goal_value(a, child, tl, me_bit)
        q += p.room_weight * min(s_me, p.room_cap) / p.room_cap
        if opp_bit:
            q += self._pressure(tl, opp_bit, me_bit)
        return Cell(q, s_me, True)

    def _pressure(self, tl: Timeline, opp_bit: int, me_bit: int) -> float:
        """Kill if the opponent cannot outlive the known bombs even without
        us in the way; otherwise reward shrinking its room with our body."""
        p = self.p
        if survivability(tl, opp_bit, 0, 0) == 0:
            return p.kill_value
        s_opp = survivability(tl, opp_bit, me_bit, p.k_attack)
        return self.trap_weight * (1 - min(s_opp, p.trap_cap) / p.trap_cap)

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
                m.cells[(a, b)] = self.evaluate(a, b, m.children)
        return m

    def viable(self, m: Matrix) -> list[int]:
        """Own actions that survive every single opponent reply."""
        return [
            a
            for a in m.mine
            if all((a, b) in m.cells and m.cells[(a, b)].s_me > 0 for b in m.theirs)
        ]

    def in_contact(self) -> bool:
        opp = self.view.opp_pos
        if opp is None:
            return False
        r, c = self.view.pos
        return abs(r - opp[0]) + abs(c - opp[1]) <= self.p.contact_dist

    def deepen(self, m: Matrix, order: list[int]) -> dict[int, Deep] | None:
        """Layer B for every action in `order`; None if the deadline hits first.

        Survivability is capped at theta: tiers only need to know whether a
        line keeps full room, some room, or none, which allows cut-offs.
        """
        theta = self.p.theta
        out: dict[int, Deep] = {}
        try:
            for a in order:
                worst = theta
                kill = True
                for b in m.theirs:
                    child = m.children.get((a, b))
                    if child is None:
                        cell = m.cells[(a, b)]
                        result = Deep(min(cell.s_me, theta), cell.alive)
                    else:
                        result = self._reply(child)
                    worst = min(worst, result.s_me)
                    kill = kill and result.kill
                    if worst == 0 and not kill:
                        break
                out[a] = Deep(worst, kill)
        except _DeadlineError:
            return None
        return out

    def _reply(self, child: sim.SimState) -> Deep:
        """Our best follow-up in `child` against the opponent's worst reply."""
        p = self.p
        me_agent, opp_agent = child.agents[self.me], child.agents[self.opp]
        rows = child.board.tolist()
        bomb_cells = {b.position for b in child.bombs}
        mine = candidate_actions(
            rows, me_agent.position, me_agent.ammo, me_agent.can_kick, bomb_cells
        )
        theirs = candidate_actions(
            rows, opp_agent.position, opp_agent.ammo, opp_agent.can_kick, bomb_cells
        )
        leaves: dict[tuple[int, int], tuple[int, Timeline | None, int]] = {}

        def leaf(a: int, b: int) -> tuple[int, Timeline | None, int]:
            """(capped own survivability, timeline or None if opponent died, opp bit)."""
            found = leaves.get((a, b))
            if found is not None:
                return found
            if self.deadline.soft():
                raise _DeadlineError
            state = sim.step(child, self._joint(a, b))
            me_leaf, opp_leaf = state.agents[self.me], state.agents[self.opp]
            if not me_leaf.is_alive:
                found = (0, None, 0)
            elif not opp_leaf.is_alive:
                found = (p.theta, None, 0)
            else:
                tl = self.cache.get(state)
                mine_bit, opp_bit = bits.bit(me_leaf.position), bits.bit(opp_leaf.position)
                s = survivability(tl, mine_bit, opp_bit, p.k_defend)
                found = (min(s, p.theta), tl, opp_bit)
            leaves[(a, b)] = found
            return found

        best = -1
        for a in mine:
            worst = p.theta
            for b in theirs:
                worst = min(worst, leaf(a, b)[0])
                if worst <= best:
                    break
            best = max(best, worst)
            if best >= p.theta:
                break

        kill = False
        if p.forced_kill_value > 0:
            for a in _kill_order(mine, me_agent.position, bomb_cells):
                if all(_forces(leaf(a, b), p.theta) for b in theirs):
                    kill = True
                    break
        return Deep(max(best, 0), kill)

    def relaxed_survivability(self, a: int, b: int) -> int:
        """Survivability ignoring the opponent's body, for the fallback ladder."""
        actions = [0, 0]
        actions[self.me], actions[self.opp] = a, b
        child = sim.step(self.root, actions)
        agent = child.agents[self.me]
        if not agent.is_alive:
            return 0
        return survivability(self.cache.get(child), bits.bit(agent.position), 0, 0)


def _merge(into: dict[int, float], extra: dict[int, float]) -> None:
    for b, v in extra.items():
        into[b] = max(into.get(b, 0.0), v)


def _tier(s: int, p: Params) -> int:
    if s >= p.theta:
        return 2
    return 1 if s > 0 else 0


def choose(
    m: Matrix,
    p: Params,
    searcher: Searcher | None = None,
    deep: dict[int, Deep] | None = None,
    avoid: int | None = None,
) -> int:
    """Best safety tier first (depth 2 when available, then depth 1), then
    the root rule plus the forced-kill bonus. `avoid` (a move that keeps
    bouncing off the opponent) is only chosen if nothing else is as safe."""
    evaluated = [a for a in m.mine if all((a, b) in m.cells for b in m.theirs)]
    if not evaluated:
        return STOP
    worst = {a: min(m.cells[(a, b)].s_me for b in m.theirs) for a in evaluated}

    def tier(a: int) -> tuple[int, int]:
        d1 = _tier(worst[a], p)
        if deep is None:
            return (d1, d1)
        return (_tier(deep[a].s_me, p) if a in deep else 0, d1)

    best = max(tier(a) for a in evaluated)
    pool = [a for a in evaluated if tier(a) == best]
    if best[0] == 0 and searcher is not None:
        pool = _fallback(evaluated, m, searcher)

    def score(a: int) -> float:
        qs = [m.cells[(a, b)].q for b in m.theirs]
        value = (1 - p.beta) * min(qs) + p.beta * sum(qs) / len(qs)
        if deep is not None and a in deep and deep[a].kill:
            value += p.forced_kill_value
        return value

    if avoid in pool and len(pool) > 1:
        pool.remove(avoid)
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

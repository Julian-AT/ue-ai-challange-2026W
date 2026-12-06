"""Layer B with cut-offs must equal an unpruned depth-2 minimax."""

import time
from collections.abc import Iterable

from group187 import bits, sim
from group187.obs import parse
from group187.params import Params
from group187.safety import survivability
from group187.search import STOP, UP, Cell, Deadline, Matrix, Searcher, candidate_actions, choose
from group187.tracker import Tracker
from tests.corpus import play

P = Params(soft_ms=10_000)


def naive(searcher: Searcher, a1: int, theirs: list[int]) -> tuple[int, bool]:
    me, opp, theta = searcher.me, searcher.opp, searcher.p.theta
    worst1, kill1 = theta, True
    for b1 in theirs:
        child = sim.step(searcher.root, searcher._joint(a1, b1))
        if not child.agents[me].alive:
            worst1, kill1 = 0, False
            continue
        if not child.agents[opp].alive:
            continue
        rows = child.board
        bombs = {b.pos for b in child.bombs}
        m_agent, o_agent = child.agents[me], child.agents[opp]
        mine2 = candidate_actions(rows, m_agent.pos, m_agent.ammo, m_agent.kick, bombs)
        theirs2 = candidate_actions(rows, o_agent.pos, o_agent.ammo, o_agent.kick, bombs)
        best2, kill2 = 0, False
        for a2 in mine2:
            worst2, forced = theta, True
            for b2 in theirs2:
                leaf = sim.step(child, searcher._joint(a2, b2))
                lm, lo = leaf.agents[me], leaf.agents[opp]
                if not lm.alive:
                    worst2, forced = 0, False
                    continue
                if not lo.alive:
                    continue
                tl = searcher.cache.get(leaf)
                s = min(survivability(tl, bits.bit(lm.pos), bits.bit(lo.pos), 3), theta)
                worst2 = min(worst2, s)
                doomed = survivability(tl, bits.bit(lo.pos), 0, 0) == 0
                forced = forced and s >= theta and doomed
            best2 = max(best2, worst2)
            kill2 = kill2 or forced
        worst1 = min(worst1, best2)
        kill1 = kill1 and kill2
    return worst1, kill1


def contact_positions(seeds: Iterable[int], per_game: int):
    for seed in seeds:
        tracker = Tracker()
        found = 0
        for step in play(("simple", "simple"), seed):
            if not step.before.agents[0].is_alive:
                break
            view = parse(step.obs[0], 0)
            tracker.update(view)
            if view.opp_pos is None:
                continue
            dist = abs(view.pos[0] - view.opp_pos[0]) + abs(view.pos[1] - view.opp_pos[1])
            if dist <= 3 and view.bombs:
                yield view, tracker
                found += 1
                if found >= per_game:
                    break


def test_pruned_layer_b_equals_naive_minimax():
    checked = kills = 0
    for view, tracker in contact_positions(range(12), 4):
        searcher = Searcher(view, tracker, P, Deadline(time.perf_counter(), P))
        m = searcher.matrix()
        viable = searcher.viable(m)
        deep = searcher.deepen(m, viable)
        assert deep is not None
        for a in viable:
            s, kill = naive(searcher, a, m.theirs)
            assert deep[a].kill == kill, (view.pos, view.opp_pos, a)
            if deep[a].s_me == 0 or s == 0:
                assert deep[a].s_me == s
            assert min(deep[a].s_me, P.theta) == s
            checked += 1
            kills += kill
    assert checked >= 40


def test_deadline_returns_none():
    view, tracker = next(contact_positions(range(1), 1))
    p = Params(soft_ms=0.0)
    searcher = Searcher(view, tracker, p, Deadline(time.perf_counter() - 1, p))
    m = Searcher(view, tracker, P, Deadline(time.perf_counter(), P)).matrix()
    if searcher.viable(m):
        assert searcher.deepen(m, searcher.viable(m)) is None


def minimax(searcher: Searcher, state: sim.State, depth: int) -> int:
    """Unpruned max over our actions of min over theirs, capped at theta."""
    me, opp, theta = searcher.me, searcher.opp, searcher.p.theta
    m_agent, o_agent = state.agents[me], state.agents[opp]
    if not m_agent.alive:
        return 0
    if not o_agent.alive:
        return theta
    if depth == 0:
        tl = searcher.cache.get(state)
        s = survivability(tl, bits.bit(m_agent.pos), bits.bit(o_agent.pos), searcher.p.k_defend)
        return min(s, theta)
    bombs = {b.pos for b in state.bombs}
    mine = candidate_actions(state.board, m_agent.pos, m_agent.ammo, m_agent.kick, bombs)
    theirs = candidate_actions(state.board, o_agent.pos, o_agent.ammo, o_agent.kick, bombs)
    return max(
        min(minimax(searcher, sim.step(state, searcher._joint(a, b)), depth - 1) for b in theirs)
        for a in mine
    )


def test_deepen_to_equals_unpruned_minimax():
    checked = 0
    for view, tracker in contact_positions(range(6), 3):
        searcher = Searcher(view, tracker, P, Deadline(time.perf_counter(), P))
        m = searcher.matrix()
        viable = searcher.viable(m)
        values = searcher.deepen_to(m, viable, 3)
        assert values is not None
        for a in viable:
            expected = min(
                minimax(searcher, sim.step(searcher.root, searcher._joint(a, b)), 2)
                for b in m.theirs
            )
            assert values[a] == expected, (view.pos, view.opp_pos, a)
            checked += 1
    assert checked >= 20


def test_deeper_tier_decides_before_shallow():
    m = Matrix([STOP, UP], [STOP])
    m.cells[(STOP, STOP)] = Cell(1.0, 100, True)
    m.cells[(UP, STOP)] = Cell(0.0, 100, True)
    assert choose(m, P, deeper=[{STOP: 0, UP: 5}]) == UP
    assert choose(m, P, deeper=[{STOP: 0, UP: 0}]) == STOP


def naive_forced(searcher: Searcher, state: sim.State, plies: int) -> bool:
    """Unpruned, unordered AND-OR: the opponent is doomed while we keep full room,
    or some action of ours forces that within `plies` moves against every reply."""
    me, opp, theta = searcher.me, searcher.opp, searcher.p.theta
    m_agent, o_agent = state.agents[me], state.agents[opp]
    if not m_agent.alive:
        return False
    if not o_agent.alive:
        return True
    tl = searcher.cache.get(state)
    s = min(survivability(tl, bits.bit(m_agent.pos), bits.bit(o_agent.pos), 3), theta)
    if s >= theta and survivability(tl, bits.bit(o_agent.pos), 0, 0) == 0:
        return True
    if plies == 0 or s == 0:
        return False
    bombs = {b.pos for b in state.bombs}
    mine = candidate_actions(state.board, m_agent.pos, m_agent.ammo, m_agent.kick, bombs)
    theirs = candidate_actions(state.board, o_agent.pos, o_agent.ammo, o_agent.kick, bombs)
    results = [
        [naive_forced(searcher, sim.step(state, searcher._joint(a, b)), plies - 1) for b in theirs]
        for a in mine
    ]
    return any(all(row) for row in results)


def test_deeper_kill_proof_equals_brute_force():
    p3 = Params(soft_ms=10_000, kill_depth=3)
    checked = deeper_only = 0
    # Seed 65 holds the corpus's only kill that needs the third ply.
    for view, tracker in contact_positions([*range(16), 65], 6):
        shallow = Searcher(view, tracker, P, Deadline(time.perf_counter(), P))
        deep_searcher = Searcher(view, tracker, p3, Deadline(time.perf_counter(), p3))
        m = deep_searcher.matrix()
        viable = deep_searcher.viable(m)
        two = shallow.deepen(shallow.matrix(), viable)
        three = deep_searcher.deepen(m, viable)
        assert two is not None and three is not None
        for a in viable:
            expected = two[a].kill or (
                two[a].s_me > 0
                and all(
                    m.cells[(a, b)].alive
                    if (child := m.children.get((a, b))) is None
                    else naive_forced(deep_searcher, child, 2)
                    for b in m.theirs
                )
            )
            assert three[a].kill == expected, (view.pos, view.opp_pos, a)
            assert three[a].s_me == two[a].s_me
            assert three[a].kill or not two[a].kill
            checked += 1
            deeper_only += three[a].kill and not two[a].kill
    assert checked >= 40
    assert deeper_only > 0


def test_deeper_proof_keeps_depth_two_result_at_deadline():
    view, tracker = next(contact_positions(range(1), 1))
    p4 = Params(soft_ms=10_000, kill_depth=4)
    searcher = Searcher(view, tracker, p4, Deadline(time.perf_counter(), p4))
    m = searcher.matrix()
    out = Searcher(view, tracker, P, Deadline(time.perf_counter(), P)).deepen(m, searcher.viable(m))
    assert out is not None
    before = dict(out)
    expired = Params(soft_ms=0.0)
    searcher.deadline = Deadline(time.perf_counter() - 1, expired)
    searcher._prove_deeper(m, out)
    assert out == before

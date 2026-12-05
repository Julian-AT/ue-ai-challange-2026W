"""Layer B with cut-offs must equal an unpruned depth-2 minimax."""

import time

from group187 import bits, sim
from group187.obs import parse
from group187.params import Params
from group187.safety import survivability
from group187.search import Deadline, Searcher, candidate_actions
from group187.tracker import Tracker
from tests.corpus import play

P = Params(soft_ms=10_000, hard_ms=10_000)


def naive(searcher: Searcher, a1: int, theirs: list[int]) -> tuple[int, bool]:
    me, opp, theta = searcher.me, searcher.opp, searcher.p.theta
    worst1, kill1 = theta, True
    for b1 in theirs:
        child = sim.step(searcher.root, searcher._joint(a1, b1))
        if not child.agents[me].is_alive:
            worst1, kill1 = 0, False
            continue
        if not child.agents[opp].is_alive:
            continue
        rows = child.board.tolist()
        bombs = {b.position for b in child.bombs}
        m_agent, o_agent = child.agents[me], child.agents[opp]
        mine2 = candidate_actions(rows, m_agent.position, m_agent.ammo, m_agent.can_kick, bombs)
        theirs2 = candidate_actions(rows, o_agent.position, o_agent.ammo, o_agent.can_kick, bombs)
        best2, kill2 = 0, False
        for a2 in mine2:
            worst2, forced = theta, True
            for b2 in theirs2:
                leaf = sim.step(child, searcher._joint(a2, b2))
                lm, lo = leaf.agents[me], leaf.agents[opp]
                if not lm.is_alive:
                    worst2, forced = 0, False
                    continue
                if not lo.is_alive:
                    continue
                tl = searcher.cache.get(leaf)
                s = min(survivability(tl, bits.bit(lm.position), bits.bit(lo.position), 3), theta)
                worst2 = min(worst2, s)
                doomed = survivability(tl, bits.bit(lo.position), 0, 0) == 0
                forced = forced and s >= theta and doomed
            best2 = max(best2, worst2)
            kill2 = kill2 or forced
        worst1 = min(worst1, best2)
        kill1 = kill1 and kill2
    return worst1, kill1


def contact_positions(seeds: range, per_game: int):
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

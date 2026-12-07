"""Survivability against a brute-force oracle built on ForwardModel.step."""

import random

import pytest
from pommerman import characters
from pommerman.forward_model import ForwardModel

from group187 import bits, sim
from group187.obs import parse
from group187.safety import spread, survivability, territory
from group187.timeline import build_timeline
from tests import engine
from tests.corpus import play
from tests.engine import EngineState
from tests.test_sim import truth_tracker

HORIZON = 12


def alone(state: EngineState, me: int) -> EngineState:
    """The same world with the opponent removed and no kicking for us."""
    s = engine.clone(state)
    other = s.agents[1 - me]
    if other.is_alive:
        s.board[other.position] = 0
        other.is_alive = False
    s.agents[me].can_kick = False
    return s


def oracle_survives(state: EngineState, me: int, horizon: int) -> bool:
    """Some sequence of Stop/Up/Down/Left/Right keeps us alive for `horizon` steps.

    Without moving bombs the world does not depend on our path, so the set of
    positions reachable at each step is an exact frontier.
    """
    worlds = [state]
    for _ in range(horizon):
        worlds.append(engine.step(worlds[-1], [0, 0]))
    frontier = {state.agents[me].position}
    for t in range(horizon):
        nxt = set()
        for pos in frontier:
            for action in range(5):
                w = engine.clone(worlds[t])
                agent = w.agents[me]
                agent.position = pos
                agent.is_alive = True
                w.board[pos] = 10 + me
                actions = [0, 0]
                actions[me] = action
                _, agents, *_ = ForwardModel.step(actions, w.board, w.agents, w.bombs, {}, w.flames)
                if agents[me].is_alive:
                    nxt.add(agents[me].position)
        frontier = nxt
        if not frontier:
            return False
    return True


def dangerous_states(seeds: range, per_game: int):
    rng = random.Random(0)
    for seed in seeds:
        candidates = []
        for step in play(("simple", "simple"), seed):
            if not step.before.bombs:
                continue
            if any(b.moving_direction is not None for b in step.before.bombs):
                continue
            for me in (0, 1):
                if step.before.agents[me].is_alive:
                    candidates.append((step, me))
        yield from rng.sample(candidates, min(per_game, len(candidates)))


def add_danger(state: EngineState, me: int, rng: random.Random) -> EngineState:
    """Extra bombs and flames on free cells near us, so some states are lost."""
    s = engine.clone(state)
    r0, c0 = s.agents[me].position
    owner = s.agents[1 - me]
    taken = {b.position for b in s.bombs} | {f.position for f in s.flames}
    for _ in range(rng.randint(1, 4)):
        r, c = r0 + rng.randint(-3, 3), c0 + rng.randint(-3, 3)
        if not (0 <= r < 11 and 0 <= c < 11) or (r, c) in taken or s.board[r, c] != 0:
            continue
        taken.add((r, c))
        if rng.random() < 0.8:
            s.bombs.append(characters.Bomb(owner, (r, c), rng.randint(1, 9), rng.randint(2, 5)))
            s.board[r, c] = 3
        else:
            s.flames.append(characters.Flame((r, c), rng.randint(0, 2)))
            s.board[r, c] = 4
    return s


def check_against_oracle(seeds: range, per_game: int) -> tuple[int, int]:
    rng = random.Random(1)
    checked = escapes = 0
    for step, me in dangerous_states(seeds, per_game):
        built = sim.build(parse(step.obs[me], me), truth_tracker(step, me))
        state = add_danger(alone(engine.to_engine(built), me), me, rng)
        tl = build_timeline(engine.to_lean(state), HORIZON)
        ours = survivability(tl, bits.bit(state.agents[me].position), 0, 0) > 0
        assert ours == oracle_survives(state, me, HORIZON), (step.obs[me]["position"], me)
        checked += 1
        escapes += ours
    return checked, escapes


def test_survivability_agrees_with_oracle():
    checked, escapes = check_against_oracle(range(4), 15)
    assert checked >= 50
    assert 0 < escapes < checked


@pytest.mark.slow
def test_survivability_agrees_with_oracle_many():
    checked, _ = check_against_oracle(range(100, 140), 25)
    assert checked >= 800


def test_spread_blocks_and_more_pessimism_never_helps():
    for step, me in dangerous_states(range(2), 20):
        state = sim.build(parse(step.obs[me], me), truth_tracker(step, me))
        tl = build_timeline(state, HORIZON)
        mine = bits.bit(state.agents[me].pos)
        other = state.agents[1 - me]
        theirs = bits.bit(other.pos) if other.alive else 0
        scores = [survivability(tl, mine, theirs, k) for k in range(5)]
        assert scores == sorted(scores, reverse=True)
        if theirs:
            layers = spread(tl, theirs, 3)
            for t in range(HORIZON):
                assert layers[t] & ~layers[t + 1] & ~tl.lethal[t + 1] == 0


def _row(free_cols: range, row: int = 0) -> int:
    out = 0
    for c in free_cols:
        out |= bits.BIT[row][c]
    return out


def test_territory_splits_a_corridor_at_the_midpoint():
    free = _row(range(11))
    mine, theirs = territory(free, bits.BIT[0][0], bits.BIT[0][10])
    assert sorted(bits.cells(mine)) == [(0, c) for c in range(5)]
    assert sorted(bits.cells(theirs)) == [(0, c) for c in range(6, 11)]


def test_territory_behind_a_wall_belongs_to_whoever_can_walk_there():
    free = _row(range(4)) | _row(range(5, 11))
    mine, theirs = territory(free, bits.BIT[0][0], bits.BIT[0][6])
    assert mine.bit_count() == 4
    assert theirs.bit_count() == 6


def test_territory_on_an_open_board_covers_every_reachable_cell_once():
    mine, theirs = territory(bits.INSIDE, bits.BIT[0][0], bits.BIT[10][10])
    assert mine & theirs == 0
    contested = bits.INSIDE & ~(mine | theirs)
    assert mine.bit_count() == theirs.bit_count()
    assert all(r + c == 10 for r, c in bits.cells(contested))

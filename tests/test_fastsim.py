"""The lean simulator must reproduce ForwardModel.step exactly."""

import random

import pytest
from pommerman import characters

from group187 import fastsim, sim
from group187.obs import parse
from tests import engine
from tests.corpus import play
from tests.engine import ACTIONS, EngineState, signature_engine, signature_lean, to_lean
from tests.test_sim import truth_tracker


def fuzz(state: EngineState, rng: random.Random) -> EngineState:
    """Give agents kick, start some bombs rolling, sprinkle bombs and flames."""
    s = engine.clone(state)
    for a in s.agents:
        a.can_kick = rng.random() < 0.6
        a.ammo = rng.randint(0, 3)
    for b in s.bombs:
        if rng.random() < 0.4:
            b.moving_direction = ACTIONS[rng.randint(1, 4)]
    taken = {b.position for b in s.bombs} | {f.position for f in s.flames}
    taken |= {a.position for a in s.agents if a.is_alive}
    for _ in range(rng.randint(0, 4)):
        pos = (rng.randrange(11), rng.randrange(11))
        if pos in taken or s.board[pos] != 0:
            continue
        taken.add(pos)
        if rng.random() < 0.7:
            owner = s.agents[rng.randint(0, 1)]
            direction = ACTIONS[rng.randint(1, 4)] if rng.random() < 0.3 else None
            s.bombs.append(
                characters.Bomb(owner, pos, rng.randint(1, 9), rng.randint(2, 5), direction)
            )
            s.board[pos] = 3
        else:
            s.flames.append(characters.Flame(pos, rng.randint(0, 2)))
            s.board[pos] = 4
    return s


def states(seeds: range, per_game: int, rng: random.Random):
    for seed in seeds:
        steps = list(play(("simple", "simple"), seed))
        for step in rng.sample(steps, min(per_game, len(steps))):
            me = 0 if step.before.agents[0].is_alive else 1
            base = engine.to_engine(sim.build(parse(step.obs[me], me), truth_tracker(step, me)))
            yield base
            yield fuzz(base, rng)


def check(seeds: range, per_game: int, depth: int) -> int:
    rng = random.Random(seeds.start)
    checked = 0
    for base in states(seeds, per_game, rng):
        for a in range(6):
            for b in range(6):
                real, lean = base, to_lean(base)
                for _ in range(depth):
                    actions = [a, b] if real is base else [rng.randrange(6), rng.randrange(6)]
                    real = engine.step(real, actions)
                    lean = fastsim.step(lean, actions)
                    assert signature_lean(lean) == signature_engine(real), actions
                    checked += 1
    return checked


def test_lean_step_matches_engine():
    assert check(range(3), 15, 3) > 5_000


@pytest.mark.slow
def test_lean_step_matches_engine_many():
    assert check(range(100, 130), 40, 4) > 100_000

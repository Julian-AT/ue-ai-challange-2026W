"""Differential tests: states rebuilt from observations must match the engine."""

import numpy as np
import pytest

from group187 import sim
from group187.obs import parse
from group187.timeline import build_timeline
from group187.tracker import OPP, Tracker
from tests.corpus import Step, Truth, play

POWERUP_LO, POWERUP_HI, FLAMES = 6, 8, 4


def truth_tracker(step: Step, me: int) -> Tracker:
    """A tracker that knows the opponent's real stats and bomb owners."""
    t = Tracker()
    opp = step.before.agents[1 - me]
    owned = [b for b in step.before.bombs if b.bomber.agent_id == 1 - me]
    t.opp.strength = t.opp.strength_hi = opp.blast_strength
    t.opp.ammo = t.opp.ammo_hi = opp.ammo + len(owned)
    t.opp.kick = t.opp.kick_hi = opp.can_kick
    t.owners = {b.position: (0 if b.bomber.agent_id == me else OPP) for b in step.before.bombs}
    return t


def flame_map(flames) -> dict:
    out: dict = {}
    for f in flames:
        out[f.position] = max(out.get(f.position, -1), f.life)
    return out


def bomb_set(bombs) -> set:
    return {(b.position, b.life, b.blast_strength, b.moving_direction) for b in bombs}


def revealed_cells(before: Truth, after: Truth) -> set:
    """Cells where a hidden item appeared; our model burns wood to passage."""
    return {p for p in before.items if p not in after.items}


def assert_matches(ours: sim.SimState, truth: Truth, skip: set) -> None:
    mask = np.ones((11, 11), dtype=bool)
    for p in skip:
        mask[p] = False
    np.testing.assert_array_equal(ours.board[mask], truth.board[mask])
    for a, b in zip(ours.agents, truth.agents, strict=True):
        assert a.is_alive == b.is_alive
        if not b.is_alive:
            continue
        assert a.position == b.position
        if a.position not in skip:
            assert (a.ammo, a.blast_strength, a.can_kick) == (b.ammo, b.blast_strength, b.can_kick)
    assert bomb_set(ours.bombs) == bomb_set(truth.bombs)
    assert flame_map(ours.flames) == flame_map(truth.flames)


def recorded_steps(specs: tuple[str, str], seeds: range):
    for seed in seeds:
        yield from play(specs, seed)


@pytest.mark.parametrize("specs", [("simple", "simple"), ("group187", "simple")])
def test_rebuilt_state_steps_like_the_engine(specs):
    checked = 0
    for step in recorded_steps(specs, range(3)):
        for me in (0, 1):
            if not step.before.agents[me].is_alive:
                continue
            view = parse(step.obs[me], me)
            ours = sim.step(sim.build(view, truth_tracker(step, me)), step.actions)
            assert_matches(ours, step.after, revealed_cells(step.before, step.after))
            checked += 1
    assert checked > 500


def test_clone_isolates_parent():
    step = next(s for s in recorded_steps(("simple", "simple"), range(1)) if len(s.before.bombs))
    root = sim.build(parse(step.obs[0], 0), truth_tracker(step, 0))
    board = root.board.copy()
    lives = [b.life for b in root.bombs]
    positions = [a.position for a in root.agents]
    for a in range(6):
        for b in range(6):
            sim.step(root, [a, b])
    np.testing.assert_array_equal(root.board, board)
    assert [b.life for b in root.bombs] == lives
    assert [a.position for a in root.agents] == positions


def test_timeline_from_obs_matches_agent_free_engine():
    """Timeline built from the observation equals stepping the true state
    with the agents removed (lethal, blocked and wood masks)."""
    checked = 0
    for step in recorded_steps(("simple", "simple"), range(4)):
        if not step.before.bombs and not step.before.flames:
            continue
        view = parse(step.obs[0], 0)
        ours = build_timeline(sim.build(view, truth_tracker(step, 0)), 12)
        truth = sim.SimState(
            step.before.board.copy(),
            step.before.agents,
            step.before.bombs,
            step.before.flames,
        )
        theirs = build_timeline(sim.clone(truth), 12)
        assert ours.lethal == theirs.lethal
        assert ours.blocked == theirs.blocked
        assert ours.wood == theirs.wood
        checked += 1
    assert checked > 100

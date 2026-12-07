"""Differential tests: states rebuilt from observations must match the engine."""

import pytest

from group187 import sim
from group187.obs import parse
from group187.timeline import build_timeline
from group187.tracker import OPP, Tracker
from tests.corpus import Step, Truth, play
from tests.engine import EngineState, engine_timeline, signature_lean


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


def truth_state(truth: Truth) -> EngineState:
    return EngineState(truth.board.copy(), truth.agents, truth.bombs, truth.flames)


def flame_map(flames) -> dict:
    out: dict = {}
    for f in flames:
        out[f[0]] = max(out.get(f[0], -1), f[1])
    return out


def assert_matches(ours: sim.State, truth: Truth, skip: set) -> None:
    for k, value in enumerate(ours.board):
        pos = (k // 11, k % 11)
        if pos not in skip:
            assert value == truth.board[pos], pos
    for a, b in zip(ours.agents, truth.agents, strict=True):
        assert a.alive == b.is_alive
        if not b.is_alive:
            continue
        assert a.pos == b.position
        if a.pos not in skip:
            assert (a.ammo, a.strength, a.kick) == (b.ammo, b.blast_strength, b.can_kick)
    ours_bombs = {(b.pos, b.life, b.strength, b.direction) for b in ours.bombs}
    truth_bombs = {
        (
            b.position,
            b.life,
            b.blast_strength,
            b.moving_direction.value if b.moving_direction is not None else 0,
        )
        for b in truth.bombs
    }
    assert ours_bombs == truth_bombs
    assert flame_map([(f.pos, f.life) for f in ours.flames]) == flame_map(
        [(f.position, f.life) for f in truth.flames]
    )


def revealed_cells(before: Truth, after: Truth) -> set:
    """Cells where a hidden item appeared; our model burns wood to passage."""
    return {p for p in before.items if p not in after.items}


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


def test_step_leaves_parent_unchanged():
    step = next(s for s in recorded_steps(("simple", "simple"), range(1)) if len(s.before.bombs))
    root = sim.build(parse(step.obs[0], 0), truth_tracker(step, 0))
    before = signature_lean(root)
    for a in range(6):
        for b in range(6):
            sim.step(root, [a, b])
    assert signature_lean(root) == before


def test_timeline_from_obs_matches_agent_free_engine():
    """Timeline built from the observation equals the engine stepping the true
    state with the agents removed (lethal, blocked and wood masks)."""
    checked = 0
    for step in recorded_steps(("simple", "simple"), range(4)):
        if not step.before.bombs and not step.before.flames:
            continue
        ours = build_timeline(sim.build(parse(step.obs[0], 0), truth_tracker(step, 0)), 12)
        lethal, blocked, wood = engine_timeline(truth_state(step.before), 12)
        assert list(ours.lethal) == lethal
        assert list(ours.blocked) == blocked
        assert list(ours.wood) == wood
        checked += 1
    assert checked > 100

import numpy as np
import pommerman
import pytest
from pommerman import agents

from arena.match import play_game
from arena.zoo import make_agent
from group187 import bits
from group187.params import Params, far
from group187.planner import blast_cells, bomb_spot_value, item_value, pull
from group187.search import (
    BOMB,
    DOWN,
    LEFT,
    RIGHT,
    STOP,
    UP,
    Cell,
    Matrix,
    candidate_actions,
    choose,
)
from group187.timeline import Timeline

P = Params()


def static_timeline(blocked: int = 0, horizon: int = 12) -> Timeline:
    n = horizon + 1
    return Timeline((0,) * n, (blocked,) * n, (0,) * n, (0,) * n)


class TestPlanner:
    def test_blast_stops_at_rigid_and_includes_first_wood(self):
        rows = np.zeros((11, 11), dtype=int)
        rows[5, 7] = 2
        rows[3, 5] = 1
        cells = set(blast_cells(rows.ravel().tolist(), (5, 5), 4))
        assert (5, 7) in cells and (5, 8) not in cells
        assert (4, 5) in cells and (3, 5) not in cells
        assert {(5, 2), (8, 5), (5, 5)} <= cells

    def test_bomb_spot_counts_fresh_wood_and_penalises_items(self):
        rows = np.zeros((11, 11), dtype=int)
        rows[5, 6] = 2
        rows[5, 4] = 2
        rows[4, 5] = 8
        value = bomb_spot_value(rows.ravel().tolist(), (5, 5), 2, bits.bit((5, 4)), 0.5, P)
        assert value == pytest.approx(0.5 * P.item_value - P.burn_item_penalty)

    def test_kick_is_worth_more_until_owned(self):
        assert item_value(8, 1, 2, False, P) > item_value(8, 1, 2, True, P)
        assert item_value(6, 1, 2, False, P) > item_value(6, 5, 2, False, P)

    def test_pull_discounts_by_steps(self):
        target = bits.bit((5, 8))
        value = pull(static_timeline(), bits.bit((5, 5)), {target: 1.0}, 0.9)
        assert value == pytest.approx(0.9**3)

    def test_pull_waits_for_lethal_cells(self):
        n = 13
        lethal = [0] * n
        for t in range(1, 5):
            lethal[t] = bits.bit((5, 6))
        walls = 0
        for c in (5, 6, 7):
            walls |= bits.bit((4, c)) | bits.bit((6, c))
        tl = Timeline(tuple(lethal), (walls,) * n, (0,) * n, (0,) * n)
        value = pull(tl, bits.bit((5, 5)), {bits.bit((5, 7)): 1.0}, 0.9)
        assert value == pytest.approx(0.9**6)


class TestSearch:
    def test_candidate_actions_skip_walls_and_bombs(self):
        rows = np.zeros((11, 11), dtype=int)
        rows[4, 5] = 1
        rows[6, 5] = 2
        assert candidate_actions(rows.ravel().tolist(), (5, 5), 1, False, {(5, 4)}) == [
            STOP,
            RIGHT,
            BOMB,
        ]
        assert candidate_actions(rows.ravel().tolist(), (5, 5), 0, True, {(5, 4)}) == [
            STOP,
            LEFT,
            RIGHT,
        ]
        assert candidate_actions(rows.ravel().tolist(), (0, 0), 1, False, {(0, 0)}) == [
            STOP,
            DOWN,
            RIGHT,
        ]

    def test_safety_tier_beats_value(self):
        m = Matrix([STOP, UP], [STOP, DOWN])
        m.cells = {
            (STOP, STOP): Cell(0.5, 100, True),
            (STOP, DOWN): Cell(0.5, 0, False),
            (UP, STOP): Cell(0.0, 100, True),
            (UP, DOWN): Cell(0.0, 100, True),
        }
        assert choose(m, P) == UP

    def test_root_rule_mixes_min_and_mean(self):
        m = Matrix([STOP, UP], [STOP, DOWN])
        m.cells = {
            (STOP, STOP): Cell(0.10, 100, True),
            (STOP, DOWN): Cell(0.10, 100, True),
            (UP, STOP): Cell(0.50, 100, True),
            (UP, DOWN): Cell(0.05, 100, True),
        }
        assert choose(m, Params(beta=0.0)) == STOP
        assert choose(m, Params(beta=0.5)) == UP

    def test_ties_go_to_the_earlier_action(self):
        m = Matrix([BOMB, UP, STOP], [STOP])
        m.cells = {(a, STOP): Cell(0.0, 100, True) for a in (BOMB, UP, STOP)}
        assert choose(m, P) == STOP


def test_notes_explain_the_chosen_action_without_changing_it():
    quiet = play_game(('group187@{"soft_ms": 1e6}', "simple"), 11, record=True)
    noted = play_game(('group187@{"soft_ms": 1e6, "notes": true}', "simple"), 11, record=True)
    assert quiet.actions == noted.actions

    agent = make_agent('group187@{"notes": true}')
    env = pommerman.make("PommeFFACompetition-v0", [agent, agents.SimpleAgent()])
    obs, _ = env.reset(seed=11)
    for _ in range(30):
        action = agent.act(obs[0], env.action_space)
        note = agent.note
        assert note is not None and note["action"] == action
        best = max(tuple(t) for t in note["tiers"].values())
        assert tuple(note["tiers"][action]) == best or not any(best)
        obs, *_ = env.step([action, 0])
    env.close()


def test_far_weights_apply_only_when_set():
    unset = Params(goal_scale_far=-1.0, gamma_far=-1.0, bomb_spot_discount_far=-1.0)
    assert far(unset) is unset
    tuned = far(Params(goal_scale_far=0.05, gamma_far=-1.0, bomb_spot_discount_far=0.7))
    assert (tuned.goal_scale, tuned.gamma, tuned.bomb_spot_discount) == (0.05, P.gamma, 0.7)

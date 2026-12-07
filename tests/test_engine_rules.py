"""Characterization tests of the course ForwardModel.

These pin down the engine semantics our timeline, safety filter and search
rely on. If the course ships a changed engine, these fail first.
"""

from collections.abc import Sequence

import numpy as np
from pommerman import characters, constants
from pommerman.forward_model import ForwardModel

A = constants.Action
It = constants.Item
FFA = constants.GameType.FFA

Pos = tuple[int, int]
State = tuple[np.ndarray, list, list, dict, list]


def bomber(aid: int, pos: Pos, kick: bool = False, ammo: int = 1, bs: int = 2):
    a = characters.Bomber(aid, FFA)
    a.set_start_position(pos)
    a.reset(ammo=ammo, blast_strength=bs, can_kick=kick)
    return a


def bomb(owner, pos: Pos, life: int, bs: int = 2, direction: A | None = None):
    return characters.Bomb(owner, pos, life, bs, moving_direction=direction)


def setup(
    agents: Sequence,
    bombs: Sequence = (),
    flames: Sequence = (),
    cells: Sequence[tuple[Pos, int]] = (),
    items: dict | None = None,
) -> State:
    board = np.zeros((11, 11), dtype=np.uint8)
    for pos, value in cells:
        board[pos] = value
    for b in bombs:
        board[b.position] = It.Bomb.value
    for f in flames:
        board[f.position] = It.Flames.value
    for a in agents:
        board[a.position] = 10 + a.agent_id
    return board, list(agents), list(bombs), dict(items or {}), list(flames)


def step(state: State, *actions: A | int) -> State:
    values = [a.value if isinstance(a, A) else a for a in actions]
    return ForwardModel.step(values, *state)


def positions(state: State) -> list[Pos]:
    return [(int(a.position[0]), int(a.position[1])) for a in state[1]]


def alive(state: State) -> list[bool]:
    return [a.is_alive for a in state[1]]


def bombs_of(state: State) -> list[tuple[Pos, int, A | None]]:
    return [
        ((int(b.position[0]), int(b.position[1])), b.life, b.moving_direction) for b in state[2]
    ]


def flame_cells(state: State) -> set[Pos]:
    return {(int(f.position[0]), int(f.position[1])) for f in state[4]}


def plus(center: Pos, reach: int) -> set[Pos]:
    r, c = center
    cells = {center}
    for d in range(1, reach + 1):
        cells |= {(r - d, c), (r + d, c), (r, c - d), (r, c + d)}
    return cells


class TestAgentCollisions:
    def test_two_agents_into_same_cell_both_bounce(self):
        s = setup([bomber(0, (5, 4)), bomber(1, (5, 6))])
        assert positions(step(s, A.Right, A.Left)) == [(5, 4), (5, 6)]

    def test_swap_places_both_bounce(self):
        s = setup([bomber(0, (5, 4)), bomber(1, (5, 5))])
        assert positions(step(s, A.Right, A.Left)) == [(5, 4), (5, 5)]

    def test_following_into_vacated_cell_is_allowed(self):
        s = setup([bomber(0, (5, 4)), bomber(1, (5, 5))])
        assert positions(step(s, A.Right, A.Right)) == [(5, 5), (5, 6)]

    def test_moving_into_standing_agent_bounces(self):
        s = setup([bomber(0, (5, 4)), bomber(1, (5, 5))])
        assert positions(step(s, A.Right, A.Stop)) == [(5, 4), (5, 5)]

    def test_moving_into_agent_laying_bomb_bounces(self):
        s = setup([bomber(0, (5, 4)), bomber(1, (5, 5))])
        r = step(s, A.Right, A.Bomb)
        assert positions(r) == [(5, 4), (5, 5)]
        assert bombs_of(r) == [((5, 5), 9, None)]

    def test_blocked_chain_bounces_the_follower(self):
        s = setup([bomber(0, (5, 4)), bomber(1, (5, 5))], cells=[((5, 6), It.Wood.value)])
        assert positions(step(s, A.Right, A.Right)) == [(5, 4), (5, 5)]

    def test_follower_bounces_when_leader_blocked_by_static_bomb(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (5, 5))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 6), 5)])
        assert positions(step(s, A.Right, A.Right)) == [(5, 4), (5, 5)]

    def test_free_follower_moves_when_leader_hits_rigid(self):
        s = setup([bomber(0, (5, 4)), bomber(1, (5, 6))], cells=[((5, 7), It.Rigid.value)])
        assert positions(step(s, A.Right, A.Right)) == [(5, 5), (5, 6)]

    def test_moving_off_board_is_a_stop(self):
        s = setup([bomber(0, (0, 4)), bomber(1, (0, 10))])
        assert positions(step(s, A.Up, A.Up)) == [(0, 4), (0, 10)]


class TestBombsAndKicks:
    def test_walking_into_static_bomb_without_kick_is_blocked(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (0, 0))
        r = step(setup([a0, a1], bombs=[bomb(a1, (5, 5), 5)]), A.Right, A.Stop)
        assert positions(r)[0] == (5, 4)
        assert bombs_of(r) == [((5, 5), 4, None)]

    def test_kicked_bomb_moves_in_kick_step_then_one_cell_per_step(self):
        a0, a1 = bomber(0, (5, 2), kick=True), bomber(1, (0, 0))
        r = step(setup([a0, a1], bombs=[bomb(a1, (5, 3), 9)]), A.Right, A.Stop)
        assert positions(r)[0] == (5, 3)
        assert bombs_of(r) == [((5, 4), 8, A.Right)]
        for expected_col, expected_life in [(5, 7), (6, 6), (7, 5)]:
            r = step(r, A.Stop, A.Stop)
            assert bombs_of(r) == [((5, expected_col), expected_life, A.Right)]

    def test_kicked_bomb_stops_adjacent_to_standing_agent(self):
        a0, a1 = bomber(0, (5, 2), kick=True), bomber(1, (5, 6))
        r = step(setup([a0, a1], bombs=[bomb(a1, (5, 3), 9)]), A.Right, A.Stop)
        r = step(r, A.Stop, A.Stop)
        assert bombs_of(r) == [((5, 5), 7, A.Right)]
        r = step(r, A.Stop, A.Stop)
        assert bombs_of(r) == [((5, 5), 6, None)]

    def test_kick_blocked_by_rigid_behind_bomb(self):
        a0, a1 = bomber(0, (5, 2), kick=True), bomber(1, (0, 0))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 3), 9)], cells=[((5, 4), It.Rigid.value)])
        r = step(s, A.Right, A.Stop)
        assert positions(r)[0] == (5, 2)
        assert bombs_of(r) == [((5, 3), 8, None)]

    def test_kick_blocked_by_powerup_behind_bomb(self):
        a0, a1 = bomber(0, (5, 2), kick=True), bomber(1, (0, 0))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 3), 9)], cells=[((5, 4), It.Kick.value)])
        r = step(s, A.Right, A.Stop)
        assert positions(r)[0] == (5, 2)
        assert bombs_of(r) == [((5, 3), 8, None)]

    def test_bomb_kicked_into_flames_explodes_same_step_and_kills_kicker(self):
        a0, a1 = bomber(0, (5, 1), kick=True), bomber(1, (0, 0))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 2), 9, bs=3)], flames=[characters.Flame((5, 3), 2)])
        r = step(s, A.Right, A.Stop)
        assert alive(r) == [False, True]
        assert bombs_of(r) == []
        assert flame_cells(r) == plus((5, 3), 2)

    def test_kicked_bomb_ticks_while_rolling(self):
        a0, a1 = bomber(0, (5, 0), kick=True), bomber(1, (0, 10))
        r = step(setup([a0, a1], bombs=[bomb(a1, (5, 1), 4)]), A.Right, A.Stop)
        assert bombs_of(r) == [((5, 2), 3, A.Right)]
        r = step(step(r, A.Stop, A.Stop), A.Stop, A.Stop)
        assert bombs_of(r) == [((5, 4), 1, A.Right)]
        assert bombs_of(step(r, A.Stop, A.Stop)) == []

    def test_cannot_step_onto_bomb_left_behind_by_other_agent(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (5, 6))
        r = step(setup([a0, a1]), A.Bomb, A.Stop)
        r = step(r, A.Up, A.Stop)
        r = step(r, A.Stop, A.Left)
        r = step(r, A.Stop, A.Left)
        assert positions(r) == [(4, 4), (5, 5)]
        assert bombs_of(r) == [((5, 4), 6, None)]

    def test_two_kickers_on_same_bomb_both_bounce(self):
        a0, a1 = bomber(0, (5, 4), kick=True), bomber(1, (5, 6), kick=True)
        r = step(setup([a0, a1], bombs=[bomb(a1, (5, 5), 5)]), A.Right, A.Left)
        assert positions(r) == [(5, 4), (5, 6)]
        assert bombs_of(r) == [((5, 5), 4, None)]

    def test_kick_cancelled_when_opponent_steps_into_target(self):
        a0, a1 = bomber(0, (5, 2), kick=True), bomber(1, (4, 4))
        r = step(setup([a0, a1], bombs=[bomb(a1, (5, 3), 9)]), A.Right, A.Down)
        assert positions(r) == [(5, 2), (5, 4)]
        assert bombs_of(r) == [((5, 3), 8, None)]

    def test_same_cell_bomb_twice_lays_only_one(self):
        a0 = bomber(0, (5, 4), ammo=2)
        r = step(setup([a0, bomber(1, (0, 10))]), A.Bomb, A.Stop)
        r = step(r, A.Bomb, A.Stop)
        assert bombs_of(r) == [((5, 4), 8, None)]
        assert a0.ammo == 1


class TestMovingBombs:
    def test_agent_moving_beside_moving_bomb_path(self):
        a0, a1 = bomber(0, (4, 5)), bomber(1, (0, 10))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 3), 9, direction=A.Right)])
        r = step(s, A.Down, A.Stop)
        assert positions(r)[0] == (5, 5)
        assert bombs_of(r) == [((5, 4), 8, A.Right)]

    def test_agent_and_moving_bomb_into_same_cell_both_stop(self):
        a0, a1 = bomber(0, (5, 5)), bomber(1, (0, 10))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 3), 9, direction=A.Right)])
        r = step(s, A.Left, A.Stop)
        assert positions(r)[0] == (5, 5)
        assert bombs_of(r) == [((5, 3), 8, None)]

    def test_following_a_moving_bomb(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (0, 10))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 5), 9, direction=A.Right)])
        r = step(s, A.Right, A.Stop)
        assert positions(r)[0] == (5, 5)
        assert bombs_of(r) == [((5, 6), 8, A.Right)]

    def test_head_on_crossing_without_kick_stops_bomb(self):
        a0, a1 = bomber(0, (5, 5)), bomber(1, (0, 10))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 4), 9, direction=A.Right)])
        r = step(s, A.Left, A.Stop)
        assert positions(r)[0] == (5, 5)
        assert bombs_of(r) == [((5, 4), 8, None)]

    def test_head_on_crossing_with_kick_reverses_bomb(self):
        a0, a1 = bomber(0, (5, 5), kick=True), bomber(1, (0, 10))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 4), 9, direction=A.Right)])
        r = step(s, A.Left, A.Stop)
        assert positions(r)[0] == (5, 4)
        assert bombs_of(r) == [((5, 3), 8, A.Left)]

    def test_moving_bomb_into_static_bomb_stops(self):
        a0, a1 = bomber(0, (0, 0)), bomber(1, (0, 10))
        bombs = [bomb(a1, (5, 3), 9, direction=A.Right), bomb(a0, (5, 4), 9)]
        r = step(setup([a0, a1], bombs=bombs), A.Stop, A.Stop)
        assert bombs_of(r) == [((5, 3), 8, None), ((5, 4), 8, None)]

    def test_two_moving_bombs_into_same_cell_both_stop(self):
        a0, a1 = bomber(0, (0, 0)), bomber(1, (0, 10))
        bombs = [bomb(a1, (5, 3), 9, direction=A.Right), bomb(a0, (5, 5), 9, direction=A.Left)]
        r = step(setup([a0, a1], bombs=bombs), A.Stop, A.Stop)
        assert bombs_of(r) == [((5, 3), 8, None), ((5, 5), 8, None)]

    def test_moving_bomb_keeps_rolling_behind_agent_walking_away(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (0, 10))
        s = setup([a0, a1], bombs=[bomb(a1, (5, 2), 9, direction=A.Right)])
        r = step(s, A.Right, A.Stop)
        assert positions(r)[0] == (5, 5)
        assert bombs_of(r) == [((5, 3), 8, A.Right)]

    def test_moving_bomb_into_flames_explodes(self):
        a0, a1 = bomber(0, (0, 0)), bomber(1, (0, 10))
        s = setup(
            [a0, a1],
            bombs=[bomb(a1, (5, 3), 9, direction=A.Right)],
            flames=[characters.Flame((5, 4), 2)],
        )
        r = step(s, A.Stop, A.Stop)
        assert bombs_of(r) == []
        assert flame_cells(r) == plus((5, 4), 1)


class TestExplosions:
    def test_blast_reaches_strength_minus_one_cells(self):
        for bs in (2, 3):
            a0, a1 = bomber(0, (0, 0)), bomber(1, (0, 10))
            r = step(setup([a0, a1], bombs=[bomb(a1, (5, 5), 1, bs=bs)]), A.Stop, A.Stop)
            assert flame_cells(r) == plus((5, 5), bs - 1)

    def test_blast_stops_at_rigid_includes_wood_passes_agents_and_items(self):
        a0, a1 = bomber(0, (5, 7), ammo=0), bomber(1, (0, 10))
        s = setup(
            [a0, a1],
            bombs=[bomb(a1, (5, 5), 1, bs=5)],
            cells=[((5, 3), It.Wood.value), ((3, 5), It.Rigid.value), ((7, 5), It.Kick.value)],
            items={(5, 3): It.ExtraBomb.value},
        )
        r = step(s, A.Stop, A.Stop)
        assert alive(r) == [False, True]
        expected = {(4, 5), (5, 3), (5, 4), (5, 5)} | {(5, c) for c in range(6, 10)}
        expected |= {(r_, 5) for r_ in range(6, 10)}
        assert flame_cells(r) == expected

    def test_flames_last_three_steps_then_reveal_hidden_item_and_destroy_exposed(self):
        a0, a1 = bomber(0, (0, 0)), bomber(1, (0, 10))
        s = setup(
            [a0, a1],
            bombs=[bomb(a1, (5, 5), 1, bs=5)],
            cells=[((5, 3), It.Wood.value), ((7, 5), It.Kick.value)],
            items={(5, 3): It.ExtraBomb.value},
        )
        r = step(s, A.Stop, A.Stop)
        for _ in range(2):
            r = step(r, A.Stop, A.Stop)
            assert r[0][5, 3] == It.Flames.value
        r = step(r, A.Stop, A.Stop)
        assert r[0][5, 3] == It.ExtraBomb.value
        assert r[0][7, 5] == It.Passage.value
        assert r[4] == []

    def test_fresh_bomb_shows_life_nine_and_explodes_nine_steps_later(self):
        a0 = bomber(0, (5, 5))
        r = step(setup([a0, bomber(1, (0, 10))]), A.Bomb, A.Stop)
        assert [b.life for b in r[2]] == [9]
        r = step(step(step(r, A.Up, A.Stop), A.Up, A.Stop), A.Left, A.Stop)
        for _ in range(5):
            r = step(r, A.Stop, A.Stop)
        assert len(r[2]) == 1
        r = step(r, A.Stop, A.Stop)
        assert r[2] == []
        assert a0.ammo == 1

    def test_chain_explosion_detonates_bomb_in_range_and_refunds_both(self):
        a0, a1 = bomber(0, (0, 0)), bomber(1, (0, 10))
        bombs = [bomb(a0, (5, 2), 1, bs=2), bomb(a1, (5, 3), 8, bs=4)]
        r = step(setup([a0, a1], bombs=bombs), A.Stop, A.Stop)
        assert r[2] == []
        assert flame_cells(r) == plus((5, 2), 1) | plus((5, 3), 3)
        assert (a0.ammo, a1.ammo) == (2, 2)

    def test_both_agents_dying_same_step(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (5, 6))
        r = step(setup([a0, a1], bombs=[bomb(a1, (5, 5), 1)]), A.Stop, A.Stop)
        assert alive(r) == [False, False]

    def test_second_blast_on_burning_wood_destroys_hidden_item(self):
        a0, a1 = bomber(0, (0, 0)), bomber(1, (0, 10))
        s = setup(
            [a0, a1],
            bombs=[bomb(a0, (5, 3), 1, bs=3)],
            cells=[((5, 5), It.Wood.value)],
            items={(5, 5): It.Kick.value},
        )
        r = step(s, A.Stop, A.Stop)
        r = step((r[0], r[1], [*r[2], bomb(a1, (5, 7), 1, bs=3)], r[3], r[4]), A.Stop, A.Stop)
        for _ in range(4):
            r = step(r, A.Stop, A.Stop)
        assert r[0][5, 5] == It.Passage.value
        assert r[3] == {}


class TestFlamesAndItems:
    def test_internal_flame_life_one_kills_life_zero_is_safe(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (2, 4))
        flames = [characters.Flame((5, 5), 1), characters.Flame((2, 5), 0)]
        r = step(setup([a0, a1], flames=flames), A.Right, A.Right)
        assert alive(r) == [False, True]

    def test_item_revealed_and_picked_up_in_same_step(self):
        a0, a1 = bomber(0, (5, 4)), bomber(1, (0, 10))
        s = setup([a0, a1], flames=[characters.Flame((5, 5), 0)], items={(5, 5): It.Kick.value})
        r = step(s, A.Right, A.Stop)
        assert positions(r)[0] == (5, 5)
        assert a0.can_kick
        assert a0.picked_up_items == 1

    def test_pickup_increases_blast_strength(self):
        a0 = bomber(0, (5, 4))
        s = setup([a0, bomber(1, (0, 10))], cells=[((5, 5), It.IncrRange.value)])
        step(s, A.Right, A.Stop)
        assert a0.blast_strength == 3
        assert a0.picked_up_items == 1

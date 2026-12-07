import numpy as np
import pytest

from arena.docker_agent import as_team_game
from arena.match import play_game


def _obs(me: int, position: tuple[int, int]) -> dict:
    board = np.zeros((11, 11), dtype=np.uint8)
    board[position] = me
    return {"board": board, "position": position, "teammate": 9, "enemies": [10, 11, 12, 13]}


@pytest.mark.parametrize(("me", "mate", "enemies"), [(10, 12, [11, 13]), (11, 13, [10, 12])])
def test_a_1v1_is_shown_as_a_team_game_with_a_dead_teammate(me, mate, enemies):
    obs = as_team_game(_obs(me, (1, 9)))
    assert obs["teammate"] == mate
    assert obs["enemies"] == enemies


@pytest.mark.slow
@pytest.mark.parametrize("spec", ["frankfurt", "eisenach", "hakozaki", "jasek"])
def test_external_agent_plays_both_corners(spec):
    for specs, seat in (((spec, "simple"), 0), (("simple", spec), 1)):
        r = play_game(specs, 0, 3.4)
        assert r.errors[seat] is None
        if spec != "hakozaki":  # exempt: it overruns every move under emulation
            assert r.overruns[seat] == 0

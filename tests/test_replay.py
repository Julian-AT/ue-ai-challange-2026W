"""Seed plus recorded actions must reproduce the played game."""

import pytest

from arena.match import play_game
from arena.replay import replay


@pytest.mark.parametrize(
    ("specs", "seed"),
    [(("simple", "simple"), 3), (("group187", "simple"), 5), (("vsa", "random"), 7)],
)
def test_replay_reaches_the_recorded_outcome(specs, seed):
    result = play_game(specs, seed, time_scale=1.0, record=True)
    assert result.actions is not None
    assert len(result.actions[0]) == result.steps
    frames = replay(result)
    assert len(frames) == result.steps + 1
    assert not any(f["done"] for f in frames[:-1])
    last = frames[-1]
    assert last["done"]
    assert tuple(a["alive"] for a in last["agents"]) == result.alive


def test_unrecorded_game_cannot_replay():
    result = play_game(("simple", "simple"), 1, record=False)
    with pytest.raises(ValueError):
        replay(result)

import pytest

from arena.match import play_game


@pytest.mark.slow
@pytest.mark.parametrize("spec", ["frankfurt", "eisenach"])
def test_external_agent_plays_both_corners_within_the_limit(spec):
    for specs, seat in (((spec, "simple"), 0), (("simple", spec), 1)):
        r = play_game(specs, 0, 3.4)
        assert r.errors[seat] is None
        assert r.overruns[seat] == 0

import math

import numpy as np
import pytest

from arena.match import GameResult
from arena.ratings import bradley_terry, elo, ratings, score_matrix


def game(a: str, b: str, outcome: str) -> GameResult:
    alive = {"a": (True, False), "b": (False, True), "draw": (True, True)}[outcome]
    return GameResult(
        specs=(a, b),
        seed=0,
        time_scale=1.0,
        alive=alive,
        items=(0, 0),
        steps=1,
        max_move_ms=(0.0, 0.0),
        overruns=(0, 0),
        errors=(None, None),
    )


def synthetic(true_elo: dict[str, float], games_per_pair: int, rng) -> list[GameResult]:
    out = []
    names = list(true_elo)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            p = 1 / (1 + 10 ** ((true_elo[b] - true_elo[a]) / 400))
            for _ in range(games_per_pair):
                out.append(game(a, b, "a" if rng.random() < p else "b"))
    return out


def test_draws_score_half_for_each_side():
    points = score_matrix([game("x", "y", "draw"), game("y", "x", "b")], ["x", "y"])
    assert points.tolist() == [[0.0, 1.5], [0.5, 0.0]]


def test_recovers_known_elo_differences():
    true = {"weak": 800.0, "mid": 1000.0, "strong": 1300.0}
    results = synthetic(true, 4000, np.random.default_rng(1))
    agents = list(true)
    got = elo(bradley_terry(score_matrix(results, agents)), agents, "mid")
    assert got["mid"] == pytest.approx(1000)
    assert got["weak"] == pytest.approx(800, abs=25)
    assert got["strong"] == pytest.approx(1300, abs=25)


def test_unbeaten_agent_gets_a_finite_rating_and_interval():
    results = [game("top", "low", "a")] * 50 + [game("low", "mid", "draw")] * 50
    out = ratings(results, ["top", "mid", "low"], anchor="low", bootstrap=20)
    value, lo, hi = out["top"]
    assert math.isfinite(value) and lo <= value <= hi
    assert value > out["mid"][0]

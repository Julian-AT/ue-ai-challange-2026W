import json
from dataclasses import replace

import numpy as np
import pytest

from arena.groupsim import p_first, pair_records
from arena.match import GameResult, play_game
from arena.roundrobin import jobs_for
from arena.runner import paired_jobs
from arena.stats import summarize, wilson
from arena.tune import SPACE, fitness, overrides, parse_field, start_point
from group187.params import Params


def result(
    specs: tuple[str, str],
    alive: tuple[bool, bool],
    items: tuple[int, int] = (0, 0),
    time_scale: float = 1.0,
) -> GameResult:
    return GameResult(
        specs=specs,
        seed=0,
        time_scale=time_scale,
        alive=alive,
        items=items,
        steps=100,
        max_move_ms=(1.0, 2.0),
        overruns=(0, 0),
        errors=(None, None),
    )


class TestWilson:
    def test_known_interval(self):
        low, high = wilson(50, 100)
        assert low == pytest.approx(0.4038, abs=1e-4)
        assert high == pytest.approx(0.5962, abs=1e-4)

    def test_extremes_stay_in_unit_interval(self):
        assert wilson(0, 10)[0] == 0.0
        assert wilson(10, 10)[1] == 1.0
        assert wilson(0, 0) == (0.0, 1.0)


class TestSummarize:
    def test_counts_from_the_named_agents_seat(self):
        games = [
            result(("us", "them"), (True, False), items=(5, 1)),
            result(("them", "us"), (True, False), items=(2, 3)),
            result(("them", "us"), (True, True)),
            result(("us", "them"), (False, False)),
            result(("us", "other"), (True, False)),
        ]
        s = summarize(games, "us", "them")
        assert (s.games, s.wins, s.losses, s.timeouts, s.double_deaths) == (4, 1, 1, 1, 1)
        assert s.items_per_game == pytest.approx(8 / 4)
        assert s.opponent_items_per_game == pytest.approx(3 / 4)
        assert s.max_move_ms == 2.0

    def test_json_round_trip(self):
        r = result(("us", "them"), (True, False), items=(4, 2))
        assert GameResult.from_json(json.loads(json.dumps(r.to_json()))) == r

    def test_json_round_trip_with_actions(self):
        r = replace(result(("us", "them"), (True, True)), actions=("012", "345"))
        assert GameResult.from_json(json.loads(json.dumps(r.to_json()))) == r

    def test_old_records_without_new_fields_load(self):
        data = result(("us", "them"), (True, True)).to_json()
        del data["p99_move_ms"], data["actions"]
        assert GameResult.from_json(data).actions is None


class TestGroupSim:
    def test_pair_records_orients_rows_to_first_agent(self):
        games = [
            result(("a", "b"), (True, False), items=(3, 1)),
            result(("b", "a"), (True, False), items=(2, 7)),
            result(("a", "b"), (True, False), time_scale=3.4),
        ]
        rows = pair_records(games, "a", "b", time_scale=1.0)
        assert rows.tolist() == [[1, 0, 3, 1], [0, 1, 7, 2]]

    def test_dominant_agent_always_wins_group(self):
        records = {
            ("a", "b"): np.array([[1, 0, 0, 0]]),
            ("a", "c"): np.array([[1, 0, 0, 0]]),
            ("b", "c"): np.array([[0, 0, 0, 0]]),
        }
        assert p_first(["a", "b", "c"], records, trials=1000) == {"a": 1.0, "b": 0.0, "c": 0.0}

    def test_items_break_point_ties(self):
        records = {
            ("a", "b"): np.array([[0, 0, 4, 2]]),
            ("a", "c"): np.array([[0, 0, 4, 9]]),
            ("b", "c"): np.array([[0, 0, 2, 9]]),
        }
        assert p_first(["a", "b", "c"], records, trials=1000)["c"] == 1.0

    def test_exact_ties_split_evenly(self):
        records = {("a", "b"): np.array([[0, 0, 1, 1]])}
        p = p_first(["a", "b"], records, trials=20_000)
        assert p["a"] == pytest.approx(0.5, abs=0.02)

    def test_missing_pairing_is_an_error(self):
        with pytest.raises(ValueError, match="no recorded games"):
            p_first(["a", "b"], {("a", "b"): np.zeros((0, 4))}, trials=10)


def test_paired_jobs_swap_seats_on_same_seed():
    assert paired_jobs("x", "y", 2, 10, 3.4) == [
        (("x", "y"), 10, 3.4, False),
        (("y", "x"), 10, 3.4, False),
        (("x", "y"), 11, 3.4, False),
        (("y", "x"), 11, 3.4, False),
    ]


def test_same_seed_replays_identically():
    first = play_game(("simple", "vsa"), seed=7)
    second = play_game(("simple", "vsa"), seed=7)
    assert first.alive == second.alive
    assert first.items == second.items
    assert first.steps == second.steps


def test_tune_maps_unit_cube_to_bounded_params():
    low = overrides([0.0] * len(SPACE))
    high = overrides([1.5] * len(SPACE))
    for d in SPACE:
        assert low[d.name] == d.lo
        assert high[d.name] == d.hi
    assert isinstance(overrides([0.37] * len(SPACE))["theta"], int)
    assert parse_field("simple=3,snap:s3=2") == {"simple": 3, "snap:s3": 2}


def test_tune_fitness_rewards_wins_and_penalises_losses():
    wins = [result(("us", "simple"), (True, False))] * 4
    losses = [result(("simple", "us"), (True, False))] * 4
    assert fitness(wins, "us", {"simple": 1}) > 0 > fitness(losses, "us", {"simple": 1})


def test_tune_starts_at_shipped_defaults():
    start = overrides(start_point())
    for name, value in start.items():
        assert value == getattr(Params(), name)


def test_round_robin_gives_heavy_pairings_more_seeds():
    jobs = jobs_for(
        ["a", "b", "c"], pairs=1, heavy={"b", "c"}, heavy_pairs=3, seed_base=0, time_scale=1.0
    )
    count = {}
    for specs, _, _, record in jobs:
        assert record
        key = frozenset(specs)
        count[key] = count.get(key, 0) + 1
    assert count == {frozenset("ab"): 2, frozenset("ac"): 2, frozenset("bc"): 6}

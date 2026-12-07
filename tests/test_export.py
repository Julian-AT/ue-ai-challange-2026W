import json
import os
from datetime import date

from arena import export
from arena.campaign import jobs_for
from arena.experiments import AGENTS, DECISIONS, EXPERIMENTS, Experiment, Variant
from arena.match import GameResult
from arena.stats import wilson


def game(specs, alive, items=(1, 2)) -> GameResult:
    return GameResult(specs, 0, 3.4, alive, items, 10, (1.0, 1.0), (0, 0), (None, None))


def test_registry_is_consistent():
    ids = [e.id for e in EXPERIMENTS]
    assert len(ids) == len(set(ids))
    assert all(e.decision in DECISIONS for e in EXPERIMENTS)
    assert len({a.spec for a in AGENTS}) == len(AGENTS)


def test_experiment_rows_count_both_seats(tmp_path, monkeypatch):
    monkeypatch.setattr(export, "RESULTS_DIR", tmp_path)
    games = [
        game(("a", "b"), (True, False)),
        game(("b", "a"), (True, True)),
        game(("b", "a"), (True, False)),
        game(("a", "b"), (True, True), items=(5, 5)),
    ]
    (tmp_path / "x.jsonl").write_text("".join(json.dumps(g.to_json()) + "\n" for g in games))
    e = Experiment("e", "t", "q", (Variant("A", "a"),), ("b",), ("x.jsonl",), "adopted", "f")
    (row,) = export.experiment_json(e)["rows"]
    assert (row["games"], row["wins"], row["losses"], row["draws"]) == (4, 1, 1, 2)
    assert row["winCi"] == list(wilson(1, 4))
    assert row["items"] == (1 + 2 + 2 + 5) / 4


def test_matrix_cells_are_mirrored():
    games = [game(("snap:s7", "simple"), (True, False))] * 3
    m = export.matrix_json(games)
    i, j = m["agents"].index("snap:s7"), m["agents"].index("simple")
    assert m["cells"][i][j]["wins"] == m["cells"][j][i]["losses"] == 3
    assert m["cells"][i][i] is None


def test_campaign_plays_each_variant_at_its_own_time_scale():
    e = next(x for x in EXPERIMENTS if x.id == "b3-cpu-speed")
    scales = {job[2] for job in jobs_for(e)}
    assert scales == {2.0, 3.4, 5.0, 8.0}
    assert all(job[3] for job in jobs_for(e))


def test_agents_without_games_get_no_rating():
    games = [game(("snap:s7", "simple"), (True, False))] * 3 + [
        game(("simple", "vsa"), (True, True))
    ]
    rows = {a["spec"]: a for a in export.agents_json(games)}
    assert rows["frankfurt"]["rating"] is None and rows["frankfurt"]["games"] == 0
    assert rows["snap:s7"]["rating"] > rows["simple"]["rating"] == 1000


def test_finished_reports_the_newest_result_file(tmp_path, monkeypatch):
    monkeypatch.setattr(export, "RESULTS_DIR", tmp_path)
    old, new = tmp_path / "old.jsonl", tmp_path / "new.jsonl"
    old.write_text("")
    new.write_text("")
    os.utime(old, (1_700_000_000, 1_700_000_000))
    os.utime(new, (1_733_400_000, 1_733_400_000))
    expected = date.fromtimestamp(1_733_400_000)
    assert export.finished(("old.jsonl", "new.jsonl", "missing.jsonl")) == (
        f"{expected.day} {expected:%b}"
    )
    assert export.finished(("missing.jsonl",)) is None

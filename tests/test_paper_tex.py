from arena import paper_tex


def agent(spec, rating, games=10, ci=(None, None)):
    return {
        "spec": spec,
        "name": f"Agent {spec}",
        "rating": rating,
        "ratingCi": list(ci),
        "games": games,
        "win": 0.5,
        "loss": 0.25,
        "draw": 0.25,
        "items": 3.25,
        "medianP99MoveMs": 12.0,
        "maxMoveMs": 40.0,
    }


def test_key_makes_letter_only_macro_names():
    assert paper_tex.key("snap:s7") == "SnapSSeven"
    assert paper_tex.key("simple") == "Simple"
    assert paper_tex.key("b2-ablations") == "BTwoAblations"


def test_missing_numbers_are_marked_not_zero():
    tex = paper_tex.numbers([agent("frankfurt", None, games=0)], {"agents": [], "cells": []}, 0)
    assert r"\newcommand{\RatingFrankfurt}{\NotAvailable{}}" in tex
    assert r"\newcommand{\WinFrankfurt}{\NotAvailable{}}" in tex


def test_numbers_format_percent_and_thousands():
    tex = paper_tex.numbers(
        [agent("simple", 1000.0, ci=(990.0, 1010.0))], {"agents": [], "cells": []}, 8100
    )
    assert r"\newcommand{\MatrixGames}{8{,}100}" in tex
    assert r"\newcommand{\WinSimple}{50.0\%}" in tex
    assert r"\newcommand{\RatingLowSimple}{990}" in tex


def test_leaderboard_lists_rated_agents_by_rating():
    rows = [agent("a", 900.0), agent("b", 1200.0), agent("c", None), agent("d", 1000.0, games=0)]
    table = paper_tex.leaderboard(rows)
    assert table.index("Agent b") < table.index("Agent a")
    assert "Agent c" not in table and "Agent d" not in table
    assert r"50.0\% & 25.0\% & 25.0\% & 3.2" in table


def test_head_to_head_macros_for_our_agent():
    cell = {"games": 4, "win": 0.75, "loss": 0.0}
    matrix = {"agents": ["snap:s7", "simple"], "cells": [[None, cell], [cell, None]]}
    tex = paper_tex.numbers([], matrix, 4)
    assert r"\newcommand{\SnapSSevenVsSimpleWin}{75.0\%}" in tex
    assert r"\newcommand{\SnapSSevenVsSimpleDraw}{25.0\%}" in tex
    assert r"\SimpleVs" not in tex


def test_head_to_head_macros_for_the_submitted_s8():
    cell = {"games": 2, "win": 0.5, "loss": 0.5}
    matrix = {"agents": ["snap:s8", "snap:s7"], "cells": [[None, cell], [cell, None]]}
    tex = paper_tex.numbers([], matrix, 2)
    assert r"\newcommand{\SnapSEightVsSnapSSevenWin}{50.0\%}" in tex
    assert r"\newcommand{\SnapSSevenVsSnapSEightLoss}{50.0\%}" in tex


def test_head_to_head_macros_for_the_past_winners():
    cell = {"games": 4, "win": 0.75, "loss": 0.0}
    matrix = {"agents": ["hakozaki", "simple"], "cells": [[None, cell], [cell, None]]}
    tex = paper_tex.numbers([], matrix, 4)
    assert r"\newcommand{\HakozakiVsSimpleWin}{75.0\%}" in tex
    assert "SimpleVsHakozaki" not in tex


def test_rating_plot_puts_the_best_on_top_and_splits_our_versions():
    rows = [
        agent("simple", 1000.0, ci=(1000.0, 1000.0)),
        agent("snap:s8", 1531.0, ci=(1510.0, 1561.0)),
        agent("frankfurt", 1421.0, ci=(1396.0, 1449.0)),
        agent("idle", None),
    ]
    tex = paper_tex.rating_plot(rows)
    assert r"\newcommand{\RatingPlotOurs}{(1531,3) += (30,0) -= (21,0)}" in tex
    assert "(1421,2) += (28,0) -= (25,0)" in tex and "(1000,1)" in tex
    assert (
        r"\newcommand{\RatingPlotLabels}{{Agent simple},{Agent frankfurt},{Agent snap:s8}}" in tex
    )
    assert r"\newcommand{\RatingPlotCount}{3}" in tex


def test_replayed_games_macro():
    tex = paper_tex.numbers([], {"agents": [], "cells": []}, 10, replayed=3)
    assert r"\newcommand{\MatrixReplayedGames}{3}" in tex

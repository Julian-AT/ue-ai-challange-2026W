"""Turn result files and the experiment registry into the web UI's data.

    python -m arena.export

Writes `web/public/data/` (agents, matrix, experiments, replays) and
`paper/generated/`. These files are generated; edit the registry or rerun
experiments instead.
"""

import json
from datetime import date
from pathlib import Path
from typing import Any

from arena import paper_tex
from arena.experiments import AGENTS, EXPERIMENTS, Experiment
from arena.match import GameResult
from arena.ratings import ratings
from arena.replay import start
from arena.runner import RESULTS_DIR, load
from arena.stats import Summary, summarize, wilson

ROOT = Path(__file__).resolve().parent.parent
WEB_DATA = ROOT / "web" / "public" / "data"
MATRIX_FILE = "b1_matrix.jsonl"
# Games in which an external agent crashed; replayed on the same seed in MATRIX_FILE.
MATRIX_ERRORS_FILE = "b1_matrix_errors.jsonl"
RESOURCES_FILE = "b9_resources.jsonl"
ANCHOR = "simple"


def results_from(files: tuple[str, ...], time_scale: float | None) -> list[GameResult]:
    out: list[GameResult] = []
    for name in files:
        path = RESULTS_DIR / name
        if path.exists():
            out += [r for r in load(path) if time_scale is None or r.time_scale == time_scale]
    return out


def summary_json(s: Summary) -> dict[str, Any]:
    n = max(s.games, 1)
    draws = s.timeouts + s.double_deaths
    return {
        "games": s.games,
        "wins": s.wins,
        "losses": s.losses,
        "draws": draws,
        "bothDead": s.double_deaths,
        "win": s.wins / n,
        "loss": s.losses / n,
        "draw": draws / n,
        "winCi": list(wilson(s.wins, s.games)),
        "lossCi": list(wilson(s.losses, s.games)),
        "items": round(s.items_per_game, 3),
        "opponentItems": round(s.opponent_items_per_game, 3),
        "maxMoveMs": s.max_move_ms,
        "overruns": s.overruns,
        "errors": s.errors,
    }


def p99_of(results: list[GameResult], spec: str) -> float:
    values = [r.p99_move_ms[seat] for r in results for seat in (0, 1) if r.specs[seat] == spec]
    values = [v for v in values if v > 0]
    return round(sorted(values)[len(values) // 2], 2) if values else 0.0


def resource_usage() -> dict[str, dict[str, Any]]:
    """B9 rows by spec; empty until `python -m arena.resources` has run."""
    path = RESULTS_DIR / RESOURCES_FILE
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return {row["spec"]: row for row in rows}


def agents_json(matrix: list[GameResult]) -> list[dict[str, Any]]:
    specs = [a.spec for a in AGENTS]
    usage = resource_usage()
    played = [s for s in specs if any(s in r.specs for r in matrix)]
    rated = ratings(matrix, played, ANCHOR) if ANCHOR in played else {}
    out = []
    for a in AGENTS:
        mine = [r for r in matrix if a.spec in r.specs]
        total = [summarize(mine, a.spec, other) for other in specs if other != a.spec]
        games = sum(s.games for s in total)
        n = max(games, 1)
        value, low, high = rated.get(a.spec, (None, None, None))
        out.append(
            {
                "spec": a.spec,
                "name": a.name,
                "kind": a.kind,
                "summary": a.summary,
                "rating": value,
                "ratingCi": [low, high],
                "games": games,
                "win": sum(s.wins for s in total) / n,
                "loss": sum(s.losses for s in total) / n,
                "draw": sum(s.timeouts + s.double_deaths for s in total) / n,
                "items": sum(s.items_per_game * s.games for s in total) / n,
                "maxMoveMs": max((s.max_move_ms for s in total), default=0.0),
                "medianP99MoveMs": p99_of(mine, a.spec),
                "overruns": sum(s.overruns for s in total),
                "peakRssMb": usage.get(a.spec, {}).get("peak_rss_mb"),
                "medianMoveMs": usage.get(a.spec, {}).get("p50_ms"),
            }
        )
    return out


def matrix_json(matrix: list[GameResult]) -> dict[str, Any]:
    specs = [a.spec for a in AGENTS]
    cells = [
        [summary_json(summarize(matrix, a, b)) if a != b else None for b in specs] for a in specs
    ]
    return {"agents": specs, "cells": cells}


def finished(files: tuple[str, ...]) -> str | None:
    """Day the last result file of an experiment was written, e.g. "6 Dec"."""
    times = [(RESULTS_DIR / f).stat().st_mtime for f in files if (RESULTS_DIR / f).exists()]
    if not times:
        return None
    day = date.fromtimestamp(max(times))
    return f"{day.day} {day:%b}"


def experiment_json(e: Experiment) -> dict[str, Any]:
    everything = results_from(e.files, None)
    rows = []
    for v in e.variants:
        scale = v.time_scale or e.time_scale
        results = [r for r in everything if scale is None or r.time_scale == scale]
        for opponent in e.opponents:
            s = summarize(results, v.spec, opponent)
            if s.games:
                rows.append(
                    {
                        "variant": v.label,
                        "opponent": opponent,
                        "timeScale": scale,
                        **summary_json(s),
                    }
                )
    return {
        "id": e.id,
        "title": e.title,
        "question": e.question,
        "decision": e.decision,
        "finding": e.finding,
        "date": finished(e.files),
        "variants": [
            {"label": v.label, "spec": v.spec, "timeScale": v.time_scale or e.time_scale}
            for v in e.variants
        ],
        "rows": rows,
    }


def replays_json(matrix: list[GameResult]) -> dict[str, list[dict[str, Any]]]:
    """Recorded games grouped by pairing: start state, actions and result."""
    out: dict[str, list[dict[str, Any]]] = {}
    for r in matrix:
        if r.actions is None:
            continue
        key = "__".join(sorted(r.specs)).replace(":", "-")
        out.setdefault(key, []).append(
            {
                "specs": list(r.specs),
                "seed": r.seed,
                "steps": r.steps,
                "alive": list(r.alive),
                "items": list(r.items),
                "actions": list(r.actions),
                **start(r.seed),
            }
        )
    for games in out.values():
        games.sort(key=lambda g: (g["seed"], g["specs"]))
    return out


def write(name: str, data: Any) -> None:
    path = WEB_DATA / name
    path.parent.mkdir(parents=True, exist_ok=True)
    compact = name.startswith("replays/")
    path.write_text(
        json.dumps(data, separators=(",", ":")) if compact else json.dumps(data, indent=1) + "\n"
    )


def main() -> None:
    matrix = results_from((MATRIX_FILE,), 3.4)
    agents = agents_json(matrix)
    cells = matrix_json(matrix)
    experiments = [experiment_json(e) for e in EXPERIMENTS]
    write("agents.json", agents)
    write("matrix.json", cells)
    write("experiments.json", experiments)
    errors = RESULTS_DIR / MATRIX_ERRORS_FILE
    replayed = len(errors.read_text().splitlines()) if errors.is_file() else 0
    paper_tex.write_all(agents, cells, experiments, len(matrix), replayed=replayed)
    replays = replays_json(matrix)
    for key, games in replays.items():
        write(f"replays/{key}.json", games)
    write(
        "replays/index.json",
        [
            {"key": key, "agents": sorted(games[0]["specs"]), "games": len(games)}
            for key, games in sorted(replays.items())
        ],
    )
    print(f"wrote {WEB_DATA} from {len(matrix)} matrix games")


if __name__ == "__main__":
    main()

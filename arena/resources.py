"""Experiment B9: move time and peak memory of every agent in the field.

    python -m arena.resources --games 10

Each agent plays SimpleAgent from both corners in its own process, so the
process's peak RSS covers this agent, the engine and SimpleAgent and nothing
else. SimpleAgent's own row is the floor that every other row includes.
Results go to arena/results/b9_resources.jsonl, one line per agent.
"""

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass

from arena.experiments import AGENTS
from arena.live import LiveGame
from arena.runner import RESULTS_DIR
from arena.stress import peak_rss_mb

OUT = RESULTS_DIR / "b9_resources.jsonl"
OPPONENT = "simple"
# They run in Docker containers, so this process's RSS would not include them.
OUT_OF_PROCESS = frozenset({"hakozaki", "jasek"})


@dataclass(frozen=True)
class Usage:
    spec: str
    games: int
    moves: int
    p50_ms: float
    p99_ms: float
    max_ms: float
    overruns: int
    errors: int
    peak_rss_mb: float


def percentile(values: list[float], q: float) -> float:
    """Nearest-rank percentile; 0 for no values."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def summarize_moves(
    spec: str, ms: list[float], games: int, overruns: int, errors: int, rss: float
) -> Usage:
    return Usage(
        spec=spec,
        games=games,
        moves=len(ms),
        p50_ms=round(percentile(ms, 0.5), 3),
        p99_ms=round(percentile(ms, 0.99), 3),
        max_ms=round(max(ms, default=0.0), 3),
        overruns=overruns,
        errors=errors,
        peak_rss_mb=round(rss, 1),
    )


def measure(spec: str, games: int, time_scale: float) -> Usage:
    """Play `games` seeds from both corners against SimpleAgent in this process."""
    ms: list[float] = []
    overruns = errors = 0
    for seed in range(games):
        for specs, seat in (((spec, OPPONENT), 0), ((OPPONENT, spec), 1)):
            game = LiveGame(specs, 9_000_000 + seed, time_scale)
            while not game.done:
                game.step()
            game.close()
            ms.extend(game.move_ms[seat])
            overruns += game.overruns[seat]
            errors += game.errors[seat] is not None
    return summarize_moves(spec, ms, 2 * games, overruns, errors, peak_rss_mb())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=10, help="seeds per agent, both corners")
    parser.add_argument("--time-scale", type=float, default=3.4)
    parser.add_argument("--one", help="measure this agent in this process and print JSON")
    args = parser.parse_args()
    if args.one:
        print(json.dumps(asdict(measure(args.one, args.games, args.time_scale))))
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        for agent in AGENTS:
            if agent.spec in OUT_OF_PROCESS:
                continue
            command = [sys.executable, "-W", "ignore", "-m", "arena.resources", "--one", agent.spec]
            command += ["--games", str(args.games), "--time-scale", str(args.time_scale)]
            line = subprocess.run(command, check=True, capture_output=True, text=True).stdout
            usage = line.strip().splitlines()[-1]
            f.write(usage + "\n")
            f.flush()
            print(usage, flush=True)


if __name__ == "__main__":
    main()

"""Worst-case move time and peak memory of group187 under i5 emulation.

    python -m arena.stress --games 20 --time-scale 3.4

Runs in one process so peak RSS covers the agent, the engine and the
opponent, an upper bound on what the tournament attributes to us.
"""

import argparse
import resource
import sys

from arena.match import play_game

OPPONENTS = ("simple", "vsa", "mcts", "statue")
RSS_LIMIT_MB = 300


def peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / 2**20 if sys.platform == "darwin" else peak / 2**10


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=10, help="games per opponent and seat")
    parser.add_argument("--time-scale", type=float, default=3.4)
    args = parser.parse_args()

    limit_ms = 500 / args.time_scale
    worst = 0.0
    overruns = errors = 0
    for opponent in OPPONENTS:
        for seed in range(args.games):
            for specs, me in ((("group187", opponent), 0), ((opponent, "group187"), 1)):
                r = play_game(specs, seed, args.time_scale)
                worst = max(worst, r.max_move_ms[me])
                overruns += r.overruns[me]
                if r.errors[me]:
                    errors += 1
                    print(f"error vs {opponent} seed {seed}:\n{r.errors[me]}")
    rss = peak_rss_mb()
    print(f"max move {worst:.1f} ms (scaled limit {limit_ms:.1f} ms), overruns {overruns}")
    print(f"errors {errors}, peak RSS {rss:.0f} MB (limit {RSS_LIMIT_MB} MB)")
    if worst > limit_ms or overruns or errors or rss > RSS_LIMIT_MB:
        sys.exit(1)


if __name__ == "__main__":
    main()

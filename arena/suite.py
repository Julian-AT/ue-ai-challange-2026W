"""Play one agent against several opponents and print a summary per opponent.

    python -m arena.suite snap:s4 --vs simple=200,mcts=100,snap:s3=200 --out s4.jsonl

Numbers are seed pairs (each played in both seats). All matchups share one
worker pool so the machine stays busy until the last game.
"""

import argparse
import json
import os
from pathlib import Path

from arena.match import GameResult
from arena.runner import RESULTS_DIR, paired_jobs, run
from arena.stats import summarize
from arena.tune import parse_field


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent")
    parser.add_argument("--vs", required=True, help="opponent=pairs,...")
    parser.add_argument("--seed-base", type=int, default=0)
    parser.add_argument("--time-scale", type=float, default=3.4)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--out", type=Path, required=True, help="JSONL name under results/")
    args = parser.parse_args()

    opponents = parse_field(args.vs)
    jobs = []
    for opponent, pairs in opponents.items():
        jobs += paired_jobs(args.agent, opponent, pairs, args.seed_base, args.time_scale)
    out = RESULTS_DIR / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    results: list[GameResult] = []
    with out.open("a") as f:
        for result in run(jobs, args.workers):
            results.append(result)
            f.write(json.dumps(result.to_json()) + "\n")
            f.flush()
    for opponent in opponents:
        print(summarize(results, args.agent, opponent).line(), flush=True)


if __name__ == "__main__":
    main()

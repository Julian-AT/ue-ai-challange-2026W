"""Run seat-swapped paired games in parallel and append them to a JSONL file.

    python -m arena.runner group187 simple --pairs 500 --time-scale 3.4

Each seed is played twice with seats swapped, so board luck cancels out.
"""

import argparse
import json
import os
from collections.abc import Iterator
from multiprocessing import Pool
from pathlib import Path

from arena.match import GameResult, play_game
from arena.stats import summarize

RESULTS_DIR = Path(__file__).parent / "results"

Job = tuple[tuple[str, str], int, float, bool]


def paired_jobs(
    a: str, b: str, pairs: int, seed_base: int, time_scale: float, record: bool = False
) -> list[Job]:
    jobs: list[Job] = []
    for seed in range(seed_base, seed_base + pairs):
        jobs.append(((a, b), seed, time_scale, record))
        jobs.append(((b, a), seed, time_scale, record))
    return jobs


def _play(job: Job) -> GameResult:
    specs, seed, time_scale, record = job
    return play_game(specs, seed, time_scale, record)


def run(jobs: list[Job], workers: int) -> Iterator[GameResult]:
    with Pool(workers, maxtasksperchild=50) as pool:
        yield from pool.imap_unordered(_play, jobs, chunksize=1)


def load(path: Path) -> list[GameResult]:
    with path.open() as f:
        return [GameResult.from_json(json.loads(line)) for line in f if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a")
    parser.add_argument("b")
    parser.add_argument("--pairs", type=int, default=100)
    parser.add_argument("--seed-base", type=int, default=0)
    parser.add_argument("--time-scale", type=float, default=1.0)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--out", type=Path, help="JSONL file, default results/<a>__<b>.jsonl")
    args = parser.parse_args()

    out: Path = args.out or RESULTS_DIR / f"{args.a}__{args.b}.jsonl".replace(":", "-")
    out.parent.mkdir(parents=True, exist_ok=True)
    jobs = paired_jobs(args.a, args.b, args.pairs, args.seed_base, args.time_scale)
    results: list[GameResult] = []
    with out.open("a") as f:
        for result in run(jobs, args.workers):
            results.append(result)
            f.write(json.dumps(result.to_json()) + "\n")
            f.flush()
    print(summarize(results, args.a, args.b).line())
    print(f"appended {len(results)} games to {out}")


if __name__ == "__main__":
    main()

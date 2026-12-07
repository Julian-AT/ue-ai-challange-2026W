"""Every agent against every other agent, recorded, in one worker pool.

    python -m arena.roundrobin simple,vsa,snap:s6,snap:s7 --pairs 50 \
        --heavy snap:s6,snap:s7 --heavy-pairs 100 --out b1_matrix.jsonl

Pairings where both agents are in `--heavy` get `--heavy-pairs` seed pairs
(search against search draws often, so it needs more games). Games already
in the output file are skipped, so an interrupted run resumes.
"""

import argparse
import itertools
import json
import os

from arena.runner import RESULTS_DIR, Job, load, paired_jobs, run


def jobs_for(
    agents: list[str],
    pairs: int,
    heavy: set[str],
    heavy_pairs: int,
    seed_base: int,
    time_scale: float,
) -> list[Job]:
    jobs: list[Job] = []
    for a, b in itertools.combinations(agents, 2):
        n = heavy_pairs if a in heavy and b in heavy else pairs
        jobs += paired_jobs(a, b, n, seed_base, time_scale, record=True)
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agents", help="comma-separated specs")
    parser.add_argument("--pairs", type=int, default=50)
    parser.add_argument("--heavy", default="", help="comma-separated specs")
    parser.add_argument("--heavy-pairs", type=int, default=100)
    parser.add_argument("--seed-base", type=int, default=1_000_000)
    parser.add_argument("--time-scale", type=float, default=3.4)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--out", required=True, help="JSONL name under results/")
    args = parser.parse_args()

    agents = args.agents.split(",")
    heavy = set(filter(None, args.heavy.split(",")))
    jobs = jobs_for(agents, args.pairs, heavy, args.heavy_pairs, args.seed_base, args.time_scale)
    out = RESULTS_DIR / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r.specs, r.seed) for r in load(out)} if out.exists() else set()
    todo = [j for j in jobs if (j[0], j[1]) not in done]
    print(f"{len(jobs)} games, {len(jobs) - len(todo)} already played", flush=True)
    with out.open("a") as f:
        for result in run(todo, args.workers):
            f.write(json.dumps(result.to_json()) + "\n")
            f.flush()


if __name__ == "__main__":
    main()

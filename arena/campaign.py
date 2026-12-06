"""Play the games of one registered experiment.

    python -m arena.campaign b2-ablations

Every variant plays every opponent on `pairs` seed pairs from the
experiment's seed base, recorded, into the experiment's first result file.
Games already in that file are skipped, so an interrupted run resumes.
"""

import argparse
import json
import os

from arena.experiments import EXPERIMENTS, Experiment
from arena.runner import RESULTS_DIR, Job, load, paired_jobs, run


def jobs_for(e: Experiment) -> list[Job]:
    pairs = dict(e.pairs)
    jobs: list[Job] = []
    for v in e.variants:
        scale = v.time_scale or e.time_scale or 3.4
        for opponent in e.opponents:
            if v.spec != opponent:
                jobs += paired_jobs(v.spec, opponent, pairs[opponent], e.seed_base, scale, True)
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=[e.id for e in EXPERIMENTS if e.pairs])
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = parser.parse_args()

    e = next(x for x in EXPERIMENTS if x.id == args.experiment)
    out = RESULTS_DIR / e.files[0]
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {(r.specs, r.seed, r.time_scale) for r in load(out)} if out.exists() else set()
    jobs = [j for j in jobs_for(e) if (j[0], j[1], j[2]) not in done]
    print(f"{e.id}: {len(jobs)} games to play", flush=True)
    with out.open("a") as f:
        for result in run(jobs, args.workers):
            f.write(json.dumps(result.to_json()) + "\n")
            f.flush()


if __name__ == "__main__":
    main()

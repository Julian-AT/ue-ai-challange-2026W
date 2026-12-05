"""CMA-ES over agent parameters, fitness from seat-swapped games.

    python -m arena.tune --base snap:s4 --run t1 --generations 20

Every candidate of a generation plays the same seeds (common random
numbers); seeds change every generation so the search cannot overfit them.
State is checkpointed after each generation; rerunning resumes.
"""

import argparse
import json
import os
import pickle
from dataclasses import dataclass
from pathlib import Path

import cma

from arena.match import GameResult
from arena.runner import paired_jobs, run
from arena.stats import summarize
from group187.params import Params

TUNE_DIR = Path(__file__).parent / "results" / "tune"
LOSS_WEIGHT = 0.6
# Items summed over all games break ties between agents with equal wins.
ITEM_WEIGHT = 0.15


@dataclass(frozen=True)
class Dim:
    name: str
    lo: float
    hi: float
    integer: bool = False

    def value(self, x: float) -> float | int:
        v = self.lo + min(1.0, max(0.0, x)) * (self.hi - self.lo)
        return round(v) if self.integer else round(v, 4)


SPACE = (
    Dim("beta", 0.0, 0.7),
    Dim("theta", 14, 60, integer=True),
    Dim("k_defend", 0, 4, integer=True),
    Dim("trap_weight", 0.0, 0.4),
    Dim("kill_value", 0.1, 0.9),
    Dim("forced_kill_value", 0.1, 0.9),
    Dim("approach_value", 0.0, 0.5),
    Dim("goal_scale", 0.005, 0.06),
    Dim("hunt_start", 0, 800, integer=True),
    Dim("hunt_trap_boost", 1.0, 4.0),
    Dim("k_attack", 0, 3, integer=True),
    Dim("bomb_spot_discount", 0.2, 1.2),
    Dim("gamma", 0.8, 0.97),
)

DEFAULT_FIELD = "simple=3,mcts=1,vsa=1"


def parse_field(text: str) -> dict[str, int]:
    """`simple=3,snap:s3=2` -> {"simple": 3, "snap:s3": 2}."""
    field = {}
    for part in text.split(","):
        name, _, weight = part.rpartition("=")
        field[name] = int(weight)
    return field


def start_point() -> list[float]:
    """The shipped defaults, in unit-cube coordinates."""
    defaults = Params()
    return [(getattr(defaults, d.name) - d.lo) / (d.hi - d.lo) for d in SPACE]


def overrides(x: list[float]) -> dict[str, float | int]:
    return {d.name: d.value(v) for d, v in zip(SPACE, x, strict=True)}


def fitness(results: list[GameResult], spec: str, field: dict[str, int]) -> float:
    """Weighted mean over opponents of win rate, minus weighted losses, plus items."""
    total = weight = 0.0
    for opponent, w in field.items():
        s = summarize(results, spec, opponent)
        if not s.games:
            continue
        score = (s.wins - LOSS_WEIGHT * (s.losses + s.double_deaths)) / s.games
        total += w * (score + ITEM_WEIGHT * s.items_per_game / 10)
        weight += w
    return total / weight if weight else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="our agent spec without overrides")
    parser.add_argument("--run", required=True, help="name of the checkpoint directory")
    parser.add_argument("--generations", type=int, default=20)
    parser.add_argument("--popsize", type=int, default=10)
    parser.add_argument("--pairs", type=int, default=12, help="seed pairs per field weight unit")
    parser.add_argument("--field", default=DEFAULT_FIELD, help="opponent=weight,...")
    parser.add_argument("--time-scale", type=float, default=3.4)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = parser.parse_args()

    field = parse_field(args.field)
    out = TUNE_DIR / args.run
    out.mkdir(parents=True, exist_ok=True)
    checkpoint = out / "es.pkl"
    if checkpoint.exists():
        es = pickle.loads(checkpoint.read_bytes())
    else:
        x0 = start_point()
        opts = {"bounds": [0, 1], "popsize": args.popsize, "seed": 1, "verbose": -9}
        es = cma.CMAEvolutionStrategy(x0, 0.25, opts)

    while es.countiter < args.generations:
        generation = es.countiter
        candidates = es.ask()
        specs = [f"{args.base}@{json.dumps(overrides(list(x)))}" for x in candidates]
        seed_base = 10_000 * (generation + 1)
        jobs = []
        for spec in specs:
            for opponent, w in field.items():
                jobs += paired_jobs(spec, opponent, w * args.pairs, seed_base, args.time_scale)
        results = list(run(jobs, args.workers))
        scores = [fitness(results, spec, field) for spec in specs]
        es.tell(candidates, [-s for s in scores])
        checkpoint.write_bytes(pickle.dumps(es))
        with (out / "log.jsonl").open("a") as f:
            for spec, score in zip(specs, scores, strict=True):
                f.write(
                    json.dumps({"generation": generation, "spec": spec, "fitness": score}) + "\n"
                )
        mean = overrides(list(es.result.xfavorite))
        print(f"gen {generation}: best {max(scores):.3f} mean-candidate {json.dumps(mean)}")
    print(json.dumps(overrides(list(es.result.xfavorite))))


if __name__ == "__main__":
    main()

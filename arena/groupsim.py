"""Monte Carlo of a round-robin group: one game per pairing, 1 point per kill.

Ranking is points, then total power-ups collected, then a coin flip. Each
simulated group bootstraps one recorded game per pairing, so items and
outcomes stay correlated the way they were in real games.

    python -m arena.groupsim group187 simple vsa mcts statue --results arena/results
"""

import argparse
from collections.abc import Iterable, Sequence
from itertools import combinations
from pathlib import Path

import numpy as np

from arena.match import GameResult
from arena.runner import load


def pair_records(
    results: Iterable[GameResult], a: str, b: str, time_scale: float | None = None
) -> np.ndarray:
    """Rows of (points_a, points_b, items_a, items_b) for every a-vs-b game."""
    rows: list[tuple[int, int, int, int]] = []
    for r in results:
        if time_scale is not None and r.time_scale != time_scale:
            continue
        if r.specs == (a, b):
            me, other = 0, 1
        elif r.specs == (b, a):
            me, other = 1, 0
        else:
            continue
        rows.append((int(r.winner == me), int(r.winner == other), r.items[me], r.items[other]))
    return np.array(rows, dtype=np.int64).reshape(-1, 4)


def p_first(
    agents: Sequence[str],
    records: dict[tuple[str, str], np.ndarray],
    trials: int = 100_000,
    seed: int = 0,
) -> dict[str, float]:
    """`records[(a, b)]` must exist for every pair in `agents` order."""
    rng = np.random.default_rng(seed)
    index = {name: i for i, name in enumerate(agents)}
    points = np.zeros((trials, len(agents)))
    items = np.zeros((trials, len(agents)))
    for a, b in combinations(agents, 2):
        rows = records[(a, b)]
        if len(rows) == 0:
            raise ValueError(f"no recorded games for {a} vs {b}")
        drawn = rows[rng.integers(0, len(rows), trials)]
        ia, ib = index[a], index[b]
        points[:, ia] += drawn[:, 0]
        points[:, ib] += drawn[:, 1]
        items[:, ia] += drawn[:, 2]
        items[:, ib] += drawn[:, 3]
    key = points * 10_000 + items + rng.random(points.shape) * 0.5
    winners = key.argmax(axis=1)
    return {name: float((winners == i).mean()) for name, i in index.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agents", nargs="+")
    parser.add_argument("--results", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--time-scale", type=float)
    parser.add_argument("--trials", type=int, default=100_000)
    args = parser.parse_args()

    results = [r for path in sorted(args.results.glob("*.jsonl")) for r in load(path)]
    records = {
        (a, b): pair_records(results, a, b, args.time_scale)
        for a, b in combinations(args.agents, 2)
    }
    for (a, b), rows in records.items():
        print(f"{a} vs {b}: {len(rows)} games")
    for name, p in sorted(p_first(args.agents, records, args.trials).items(), key=lambda x: -x[1]):
        print(f"P(1st) {name}: {p:.3f}")


if __name__ == "__main__":
    main()

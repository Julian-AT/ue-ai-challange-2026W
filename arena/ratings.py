"""Bradley-Terry ratings on an Elo scale from game results.

A win scores 1, a draw (both alive or both dead) 0.5 for each side. Every
pairing that was played also gets one virtual draw, so an agent that never
lost still gets a finite rating. Ratings are anchored so that `anchor`
sits at 1000; 400 points mean 10:1 expected score odds.
"""

import math
from collections.abc import Iterable

import numpy as np

from arena.match import GameResult

PRIOR_DRAWS = 1.0


def score_matrix(results: Iterable[GameResult], agents: list[str]) -> np.ndarray:
    """points[i, j] = points agent i scored against agent j."""
    index = {a: k for k, a in enumerate(agents)}
    points = np.zeros((len(agents), len(agents)))
    for r in results:
        if r.specs[0] not in index or r.specs[1] not in index or r.specs[0] == r.specs[1]:
            continue
        i, j = index[r.specs[0]], index[r.specs[1]]
        if r.winner == 0:
            points[i, j] += 1
        elif r.winner == 1:
            points[j, i] += 1
        else:
            points[i, j] += 0.5
            points[j, i] += 0.5
    return points


def bradley_terry(points: np.ndarray, iterations: int = 2000) -> np.ndarray:
    """Strengths by the minorization-maximization update (Hunter 2004)."""
    played = points + points.T
    prior = np.where(played > 0, PRIOR_DRAWS / 2, 0.0)
    np.fill_diagonal(prior, 0.0)
    wins = points + prior
    games = wins + wins.T
    strength = np.ones(len(points))
    for _ in range(iterations):
        denom = (games / (strength[:, None] + strength[None, :])).sum(axis=1)
        updated = wins.sum(axis=1) / np.maximum(denom, 1e-12)
        updated /= math.exp(np.log(updated).mean())
        if np.allclose(updated, strength, rtol=1e-10, atol=0):
            return updated
        strength = updated
    return strength


def elo(strength: np.ndarray, agents: list[str], anchor: str) -> dict[str, float]:
    base = strength[agents.index(anchor)]
    return {a: 1000 + 400 * math.log10(s / base) for a, s in zip(agents, strength, strict=True)}


def ratings(
    results: list[GameResult],
    agents: list[str],
    anchor: str,
    bootstrap: int = 200,
    seed: int = 0,
) -> dict[str, tuple[float, float, float]]:
    """Rating plus a 95% bootstrap interval (games resampled within pairings)."""
    point = elo(bradley_terry(score_matrix(results, agents)), agents, anchor)
    by_pair: dict[frozenset[str], list[GameResult]] = {}
    for r in results:
        by_pair.setdefault(frozenset(r.specs), []).append(r)
    rng = np.random.default_rng(seed)
    samples: dict[str, list[float]] = {a: [] for a in agents}
    for _ in range(bootstrap):
        resampled: list[GameResult] = []
        for games in by_pair.values():
            picks = rng.integers(0, len(games), len(games))
            resampled += [games[k] for k in picks]
        for a, value in elo(bradley_terry(score_matrix(resampled, agents)), agents, anchor).items():
            samples[a].append(value)
    out = {}
    for a in agents:
        low, high = np.percentile(samples[a], [2.5, 97.5]) if bootstrap else (point[a], point[a])
        out[a] = (point[a], float(low), float(high))
    return out

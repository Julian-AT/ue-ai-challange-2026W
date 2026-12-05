"""Aggregate game results from one agent's perspective."""

import math
from collections.abc import Iterable
from dataclasses import dataclass

from arena.match import GameResult


def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a binomial proportion."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


@dataclass(frozen=True)
class Summary:
    spec: str
    opponent: str
    games: int
    wins: int
    losses: int
    timeouts: int
    double_deaths: int
    items_per_game: float
    opponent_items_per_game: float
    median_steps: int
    max_move_ms: float
    overruns: int
    errors: int

    @property
    def win_ci(self) -> tuple[float, float]:
        return wilson(self.wins, self.games)

    @property
    def loss_ci(self) -> tuple[float, float]:
        return wilson(self.losses, self.games)

    def line(self) -> str:
        wl, wh = self.win_ci
        ll, lh = self.loss_ci
        n = max(self.games, 1)
        return (
            f"{self.spec} vs {self.opponent}: n={self.games} "
            f"win {self.wins / n:.3f} [{wl:.3f},{wh:.3f}] "
            f"loss {self.losses / n:.3f} [{ll:.3f},{lh:.3f}] "
            f"timeout {self.timeouts / n:.3f} both-dead {self.double_deaths / n:.3f} "
            f"items {self.items_per_game:.2f}/{self.opponent_items_per_game:.2f} "
            f"median-steps {self.median_steps} max-move {self.max_move_ms:.1f}ms "
            f"overruns {self.overruns} errors {self.errors}"
        )


def summarize(results: Iterable[GameResult], spec: str, opponent: str) -> Summary:
    """Counts only games between exactly `spec` and `opponent`, in either seat."""
    wins = losses = timeouts = double_deaths = items = opp_items = overruns = errors = 0
    steps: list[int] = []
    max_ms = 0.0
    for r in results:
        if r.specs == (spec, opponent):
            me = 0
        elif r.specs == (opponent, spec):
            me = 1
        else:
            continue
        other = 1 - me
        steps.append(r.steps)
        items += r.items[me]
        opp_items += r.items[other]
        max_ms = max(max_ms, r.max_move_ms[me])
        overruns += r.overruns[me]
        errors += r.errors[me] is not None
        if r.winner == me:
            wins += 1
        elif r.winner == other:
            losses += 1
        elif r.alive == (True, True):
            timeouts += 1
        else:
            double_deaths += 1
    n = len(steps)
    return Summary(
        spec=spec,
        opponent=opponent,
        games=n,
        wins=wins,
        losses=losses,
        timeouts=timeouts,
        double_deaths=double_deaths,
        items_per_game=items / n if n else 0.0,
        opponent_items_per_game=opp_items / n if n else 0.0,
        median_steps=sorted(steps)[n // 2] if n else 0,
        max_move_ms=max_ms,
        overruns=overruns,
        errors=errors,
    )

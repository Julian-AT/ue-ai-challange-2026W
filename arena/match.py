"""Play one seeded game and record what the tournament scores."""

import random
import time
import traceback
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pommerman

from arena.zoo import make_agent

MOVE_LIMIT_S = 0.5
STOP = 0


@dataclass(frozen=True)
class GameResult:
    """Outcome from seat 0's and seat 1's perspective (seat 0 starts at (1, 1))."""

    specs: tuple[str, str]
    seed: int
    time_scale: float
    alive: tuple[bool, bool]
    items: tuple[int, int]
    steps: int
    max_move_ms: tuple[float, float]
    overruns: tuple[int, int]
    errors: tuple[str | None, str | None]

    @property
    def winner(self) -> int | None:
        if self.alive == (True, False):
            return 0
        if self.alive == (False, True):
            return 1
        return None

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_json(data: dict[str, Any]) -> "GameResult":
        def pair(key: str) -> tuple[Any, Any]:
            first, second = data[key]
            return first, second

        return GameResult(
            specs=pair("specs"),
            seed=data["seed"],
            time_scale=data["time_scale"],
            alive=pair("alive"),
            items=pair("items"),
            steps=data["steps"],
            max_move_ms=pair("max_move_ms"),
            overruns=pair("overruns"),
            errors=pair("errors"),
        )


def play_game(specs: tuple[str, str], seed: int, time_scale: float = 1.0) -> GameResult:
    """Moves over the scaled limit are replaced by Stop, as the tournament does."""
    random.seed(seed)
    np.random.seed(seed % 2**32)
    players = [make_agent(spec, time_scale) for spec in specs]
    env = pommerman.make("PommeFFACompetition-v0", players)
    obs, _ = env.reset(seed=seed)
    limit_s = MOVE_LIMIT_S / time_scale
    max_ms = [0.0, 0.0]
    overruns = [0, 0]
    errors: list[str | None] = [None, None]
    steps = 0
    done = False
    while not done:
        actions = []
        for seat, player in enumerate(players):
            if not player.is_alive:
                actions.append(STOP)
                continue
            start = time.perf_counter()
            try:
                action = int(player.act(obs[seat], env.action_space))
            except Exception:
                errors[seat] = errors[seat] or traceback.format_exc(limit=5)
                action = STOP
            elapsed = time.perf_counter() - start
            max_ms[seat] = max(max_ms[seat], elapsed * 1000)
            if elapsed > limit_s:
                overruns[seat] += 1
                action = STOP
            actions.append(action)
        obs, _, terminated, truncated, _ = env.step(actions)
        steps += 1
        done = terminated or truncated
    env.close()
    return GameResult(
        specs=specs,
        seed=seed,
        time_scale=time_scale,
        alive=(players[0].is_alive, players[1].is_alive),
        items=(players[0].picked_up_items, players[1].picked_up_items),
        steps=steps,
        max_move_ms=(round(max_ms[0], 2), round(max_ms[1], 2)),
        overruns=(overruns[0], overruns[1]),
        errors=(errors[0], errors[1]),
    )

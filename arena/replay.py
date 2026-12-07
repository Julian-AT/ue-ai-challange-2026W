"""Rebuild a recorded game from its seed and actions.

`play_game(..., record=True)` stores one action digit per step and seat.
The env is deterministic given the seed, so stepping it with the recorded
actions reproduces every board without running the agents again.
"""

import random
from collections.abc import Iterator
from typing import Any

import numpy as np
import pommerman
from pommerman import agents

from arena.live import frame, start_state
from arena.match import GameResult

Frame = dict[str, Any]


def start(seed: int) -> dict[str, Any]:
    """The board and hidden items of a seed's game as CPython generates them."""
    random.seed(seed)
    np.random.seed(seed % 2**32)
    env = pommerman.make("PommeFFACompetition-v0", [agents.BaseAgent(), agents.BaseAgent()])
    env.reset(seed=seed)
    state = start_state(env)
    env.close()
    return state


def frames(seed: int, actions: tuple[str, str]) -> Iterator[Frame]:
    """Frame 0 is the start; frame t is the state after step t."""
    random.seed(seed)
    np.random.seed(seed % 2**32)
    env = pommerman.make("PommeFFACompetition-v0", [agents.BaseAgent(), agents.BaseAgent()])
    env.reset(seed=seed)
    yield frame(env) | {"done": False}
    for a, b in zip(actions[0], actions[1], strict=True):
        _, _, terminated, truncated, _ = env.step([int(a), int(b)])
        yield frame(env) | {"done": bool(terminated or truncated)}
    env.close()


def replay(result: GameResult) -> list[Frame]:
    if result.actions is None:
        raise ValueError("game was played without record=True")
    return list(frames(result.seed, result.actions))

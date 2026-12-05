"""Recorded game steps with the engine's hidden truth, for differential tests."""

import random
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import pommerman
from pommerman import characters

from arena.zoo import make_agent


@dataclass
class Truth:
    board: np.ndarray
    agents: list[characters.Bomber]
    bombs: list[characters.Bomb]
    flames: list[characters.Flame]
    items: dict


@dataclass
class Step:
    obs: tuple
    actions: list[int]
    before: Truth
    after: Truth


def _snapshot(env) -> Truth:
    u = env.unwrapped
    agents = []
    mapping = {}
    for a in u._agents:
        copy = characters.Bomber.__new__(characters.Bomber)
        copy.__dict__.update(a._character.__dict__)
        agents.append(copy)
        mapping[id(a._character)] = copy
    bombs = []
    for b in u._bombs:
        copy = characters.Bomb.__new__(characters.Bomb)
        copy.__dict__.update(b.__dict__)
        copy.bomber = mapping.get(id(b.bomber), b.bomber)
        bombs.append(copy)
    flames = [characters.Flame(f.position, f.life) for f in u._flames]
    return Truth(u._board.copy(), agents, bombs, flames, dict(u._items))


def play(specs: tuple[str, str], seed: int, max_steps: int = 801) -> Iterator[Step]:
    random.seed(seed)
    np.random.seed(seed)
    players = [make_agent(s) for s in specs]
    env = pommerman.make("PommeFFACompetition-v0", players)
    obs, _ = env.reset(seed=seed)
    for _ in range(max_steps):
        before = _snapshot(env)
        actions = [
            int(p.act(obs[i], env.action_space)) if p.is_alive else 0 for i, p in enumerate(players)
        ]
        next_obs, _, terminated, truncated, _ = env.step(actions)
        yield Step(obs, actions, before, _snapshot(env))
        obs = next_obs
        if terminated or truncated:
            break
    env.close()

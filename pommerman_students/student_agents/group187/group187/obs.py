"""Typed, numpy-free view of one observation."""

from dataclasses import dataclass
from typing import Any

import numpy as np

Pos = tuple[int, int]


@dataclass(frozen=True)
class BombObs:
    pos: Pos
    life: int
    strength: int
    direction: int


@dataclass(frozen=True)
class View:
    board: np.ndarray
    me: int
    pos: Pos
    ammo: int
    strength: int
    can_kick: bool
    opp_pos: Pos | None
    bombs: tuple[BombObs, ...]
    flames: tuple[tuple[Pos, int], ...]

    @property
    def opp(self) -> int:
        return 1 - self.me


def own_obs(obs: Any, agent_id: int) -> dict:
    """The tournament passes a dict; check_submission passes one obs per agent."""
    if isinstance(obs, dict):
        return obs
    for candidate in obs:
        r, c = candidate["position"]
        if candidate["board"][r, c] == 10 + agent_id:
            return candidate
    return obs[0]


def parse(obs: dict, agent_id: int) -> View:
    board = np.asarray(obs["board"], dtype=np.uint8)
    pos = (int(obs["position"][0]), int(obs["position"][1]))
    me = int(board[pos]) - 10 if board[pos] >= 10 else agent_id
    found = np.argwhere(board == 10 + (1 - me))
    opp_pos = (int(found[0][0]), int(found[0][1])) if len(found) else None
    life = obs["bomb_life"]
    strength = obs["bomb_blast_strength"]
    direction = obs["bomb_moving_direction"]
    bombs = tuple(
        BombObs((int(r), int(c)), int(life[r, c]), int(strength[r, c]), int(direction[r, c]))
        for r, c in np.argwhere(life > 0)
    )
    flame_life = obs["flame_life"]
    flames = tuple(
        ((int(r), int(c)), int(flame_life[r, c])) for r, c in np.argwhere(flame_life > 0)
    )
    return View(
        board=board,
        me=me,
        pos=pos,
        ammo=int(obs["ammo"]),
        strength=int(obs["blast_strength"]),
        can_kick=bool(obs["can_kick"]),
        opp_pos=opp_pos,
        bombs=bombs,
        flames=flames,
    )

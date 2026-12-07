"""Görög's eisenach agent (2nd at the NeurIPS 2018 team competition) as a sparring partner.

Dev only: built by `arena/eisenach_build.sh` from `gorogm/pommerman_cpp` at the
commit of the published 2018 image (MIT). Like frankfurt it only knows team
games, so a 1v1 game is passed as a team game with both teammates dead, and it
searches against its own clock (tuned for the 2018 limit of 100 ms).
"""

import ctypes
import os
from pathlib import Path
from typing import Any

import numpy as np
from pommerman import agents

from arena.frankfurt import _plane, _quiet_stdout, _value

LIB = Path(__file__).resolve().parent.parent / "build" / "eisenach" / "libeisenach.dylib"
_lib: ctypes.CDLL | None = None


def _load() -> ctypes.CDLL:
    global _lib
    if _lib is not None:
        return _lib
    if not LIB.exists():
        raise FileNotFoundError(f"{LIB} missing; run arena/eisenach_build.sh")
    lib = ctypes.CDLL(str(LIB))
    f64 = ctypes.POINTER(ctypes.c_double)
    lib.c_getStep_eisenach.argtypes = [
        ctypes.c_int,
        *[ctypes.c_bool] * 4,
        ctypes.POINTER(ctypes.c_uint8),
        f64,
        f64,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_bool,
        ctypes.c_int,
        ctypes.c_int,
    ]
    lib.c_getStep_eisenach.restype = ctypes.c_int
    lib.c_init_agent_eisenach.argtypes = [ctypes.c_int]
    _lib = lib
    return lib


class Eisenach(agents.BaseAgent):
    def __init__(self, threads: int = 1) -> None:
        super().__init__()
        os.environ["OMP_THREAD_LIMIT"] = str(threads)
        os.environ["KMP_WARNINGS"] = "0"

    def init_agent(self, id_: int, game_type: Any) -> None:
        super().init_agent(id_, game_type)
        _load().c_init_agent_eisenach(id_)

    def act(self, obs: Any, action_space: Any) -> int:
        if isinstance(obs, tuple):
            obs = obs[0]
        alive = {_value(a) for a in obs["alive"]}
        board = _plane(obs, "board", np.uint8)
        life = _plane(obs, "bomb_life", np.float64)
        strength = _plane(obs, "bomb_blast_strength", np.float64)
        f64 = ctypes.POINTER(ctypes.c_double)
        with _quiet_stdout():
            return int(
                _load().c_getStep_eisenach(
                    self.agent_id,
                    *[10 + k in alive for k in range(4)],
                    board.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
                    life.ctypes.data_as(f64),
                    strength.ctypes.data_as(f64),
                    int(obs["position"][0]),
                    int(obs["position"][1]),
                    int(obs["blast_strength"]),
                    bool(obs["can_kick"]),
                    int(obs["ammo"]),
                    10 + (self.agent_id + 2) % 4,
                )
            )

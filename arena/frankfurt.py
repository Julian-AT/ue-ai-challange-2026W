"""Görög's frankfurt agent (NeurIPS 2019 Pommerman winner) as a sparring partner.

Dev only: the C++ library is built by `arena/frankfurt_build.sh` from
`gorogm/pommerman_cpp` (MIT). It only supports team games, so a 1v1 game
is passed as a team game in which both teammates (agents 2 and 3) are
dead. It searches with its own internal clock (about 130 ms per move,
OpenMP over the six root moves), so `threads` caps how many cores one game
may use when many games run in parallel.
"""

import ctypes
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np
from pommerman import agents

LIB = Path(__file__).resolve().parent.parent / "build" / "frankfurt" / "libpommerman.dylib"
TEAM_GAME = 2
_lib: ctypes.CDLL | None = None


def _load() -> ctypes.CDLL:
    global _lib
    if _lib is not None:
        return _lib
    if not LIB.exists():
        raise FileNotFoundError(f"{LIB} missing; run arena/frankfurt_build.sh")
    lib = ctypes.CDLL(str(LIB))
    f64 = ctypes.POINTER(ctypes.c_double)
    lib.c_getStep_frankfurt.argtypes = [
        ctypes.c_int,
        *[ctypes.c_bool] * 4,
        ctypes.POINTER(ctypes.c_uint8),
        f64,
        f64,
        f64,
        f64,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_bool,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
    ]
    lib.c_getStep_frankfurt.restype = ctypes.c_int
    lib.c_init_agent_frankfurt.argtypes = [ctypes.c_int]
    _lib = lib
    return lib


@contextmanager
def _quiet_stdout() -> Iterator[None]:
    """The library prints a debug line per move to the C stdout."""
    sys.stdout.flush()
    saved = os.dup(1)
    devnull = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull, 1)
        yield
    finally:
        os.dup2(saved, 1)
        os.close(devnull)
        os.close(saved)


def _plane(obs: dict[str, Any], key: str, dtype: type) -> np.ndarray:
    return np.ascontiguousarray(np.asarray(obs[key]), dtype=dtype)


def _value(x: Any) -> int:
    return int(x.value) if hasattr(x, "value") else int(x)


class Frankfurt(agents.BaseAgent):
    def __init__(self, threads: int = 1) -> None:
        super().__init__()
        os.environ["OMP_THREAD_LIMIT"] = str(threads)
        os.environ["KMP_WARNINGS"] = "0"

    def init_agent(self, id_: int, game_type: Any) -> None:
        super().init_agent(id_, game_type)
        _load().c_init_agent_frankfurt(id_)

    def act(self, obs: Any, action_space: Any) -> int:
        if isinstance(obs, tuple):
            obs = obs[0]
        alive = {_value(a) for a in obs["alive"]}
        planes = {
            "board": _plane(obs, "board", np.uint8),
            "bomb_life": _plane(obs, "bomb_life", np.float64),
            "bomb_blast_strength": _plane(obs, "bomb_blast_strength", np.float64),
            "bomb_moving_direction": _plane(obs, "bomb_moving_direction", np.float64),
            "flame_life": _plane(obs, "flame_life", np.float64),
        }
        with _quiet_stdout():
            return self._step(obs, alive, planes)

    def _step(self, obs: dict[str, Any], alive: set[int], planes: dict[str, np.ndarray]) -> int:
        f64 = ctypes.POINTER(ctypes.c_double)
        return int(
            _load().c_getStep_frankfurt(
                self.agent_id,
                *[10 + k in alive for k in range(4)],
                planes["board"].ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
                planes["bomb_life"].ctypes.data_as(f64),
                planes["bomb_blast_strength"].ctypes.data_as(f64),
                planes["bomb_moving_direction"].ctypes.data_as(f64),
                planes["flame_life"].ctypes.data_as(f64),
                int(obs["position"][0]),
                int(obs["position"][1]),
                int(obs["blast_strength"]),
                bool(obs["can_kick"]),
                int(obs["ammo"]),
                TEAM_GAME,
                10 + (self.agent_id + 2) % 4,
                -1,
                -1,
            )
        )

"""One game advanced step by step: the arena's game loop and the browser's.

`arena.match.play_game` runs it to the end; the web worker (Pyodide) calls
`step` per frame so the board can be drawn at any speed.
"""

import random
import time
import traceback
from collections.abc import Callable
from dataclasses import fields, replace
from pathlib import Path
from typing import Any, Protocol, cast

import numpy as np
import pommerman
from pommerman import agents

from arena.zoo import make_agent

MOVE_LIMIT_S = 0.5
STOP = 0
DQN_WEIGHTS = Path(__file__).parent / "dqn.npz"
CELL = "0123456789abcd"

Factory = Callable[[str, float], agents.BaseAgent]


def _pos(position: Any) -> list[int]:
    return [int(position[0]), int(position[1])]


def frame(wrapped: Any) -> dict[str, Any]:
    """The env's state as plain JSON-ready values (board rows, agents, bombs, flames)."""
    env = wrapped.unwrapped
    return {
        "step": int(env._step_count),
        "board": env._board.astype(int).tolist(),
        "agents": [
            {
                "pos": _pos(a.position),
                "alive": bool(a.is_alive),
                "ammo": int(a.ammo),
                "strength": int(a.blast_strength),
                "kick": bool(a.can_kick),
            }
            for a in env._agents
        ],
        "bombs": [
            {
                "pos": _pos(b.position),
                "life": int(b.life),
                "strength": int(b.blast_strength),
                "owner": int(b.bomber.agent_id),
                "moving": int(b.moving_direction.value) if b.moving_direction is not None else 0,
            }
            for b in env._bombs
        ],
        "flames": [{"pos": _pos(f.position), "life": int(f.life)} for f in env._flames],
    }


def start_state(wrapped: Any) -> dict[str, Any]:
    """Board (one character per cell) and hidden items right after reset."""
    env = wrapped.unwrapped
    return {
        "board": "".join(CELL[int(v)] for v in env._board.ravel()),
        "items": [[int(r), int(c), int(v)] for (r, c), v in sorted(env._items.items())],
    }


def set_start(wrapped: Any, state: dict[str, Any]) -> None:
    """Overwrite the generated board and items with a recorded start state.

    Needed in the browser: pommerman samples board cells from a set, and wasm
    CPython orders sets differently (32-bit hashes), so the same seed gives
    a different board there.
    """
    env = wrapped.unwrapped
    cells = [CELL.index(ch) for ch in state["board"]]
    env._board = np.array(cells, dtype=env._board.dtype).reshape(env._board.shape)
    env._items = {(r, c): v for r, c, v in state["items"]}


def browser_agent(spec: str, time_scale: float) -> agents.BaseAgent:
    """Like `make_agent`, but the DQN runs on numpy since torch is not available."""
    if spec == "dqn":
        from arena.dqn_numpy import NumpyDQN

        return NumpyDQN(DQN_WEIGHTS)
    return make_agent(spec, time_scale)


class _Tunable(Protocol):
    params: Any


def _enable_notes(player: agents.BaseAgent) -> None:
    """Our agents from S7 on can explain their moves; older snapshots cannot."""
    params = getattr(player, "params", None)
    if params is not None and "notes" in {f.name for f in fields(params)}:
        cast(_Tunable, player).params = replace(params, notes=True)


class LiveGame:
    """Moves over the scaled limit are replaced by Stop, as the tournament does.

    An agent with `exempt_from_limit` (an emulated external one) keeps every
    move; its move times and moves over the limit are still recorded.
    """

    def __init__(
        self,
        specs: tuple[str, str],
        seed: int,
        time_scale: float = 1.0,
        notes: bool = False,
        factory: Factory = make_agent,
    ) -> None:
        random.seed(seed)
        np.random.seed(seed % 2**32)
        self.players = [factory(spec, time_scale) for spec in specs]
        if notes:
            for player in self.players:
                _enable_notes(player)
        self.env = pommerman.make("PommeFFACompetition-v0", self.players)
        self.obs, _ = self.env.reset(seed=seed)
        self.limit_s = MOVE_LIMIT_S / time_scale
        self.move_ms: list[list[float]] = [[], []]
        self.overruns = [0, 0]
        self.errors: list[str | None] = [None, None]
        self.sent: list[list[str]] = [[], []]
        self.last_ms = [0.0, 0.0]
        self.steps = 0
        self.done = False

    def step(self) -> list[int]:
        actions = []
        for seat, player in enumerate(self.players):
            self.last_ms[seat] = 0.0
            if not player.is_alive:
                actions.append(STOP)
                continue
            start = time.perf_counter()
            try:
                action = int(player.act(self.obs[seat], self.env.action_space))
            except Exception:
                self.errors[seat] = self.errors[seat] or traceback.format_exc(limit=5)
                action = STOP
            elapsed = time.perf_counter() - start
            self.move_ms[seat].append(elapsed * 1000)
            self.last_ms[seat] = elapsed * 1000
            if elapsed > self.limit_s:
                self.overruns[seat] += 1
                if not getattr(player, "exempt_from_limit", False):
                    action = STOP
            actions.append(action)
        for seat in (0, 1):
            self.sent[seat].append(str(actions[seat]))
        self.obs, _, terminated, truncated, _ = self.env.step(actions)
        self.steps += 1
        self.done = bool(terminated or truncated)
        return actions

    def frame(self) -> dict[str, Any]:
        return frame(self.env) | {"done": self.done}

    def notes(self) -> list[dict | None]:
        return [getattr(p, "note", None) for p in self.players]

    def alive(self) -> tuple[bool, bool]:
        return bool(self.players[0].is_alive), bool(self.players[1].is_alive)

    def items(self) -> tuple[int, int]:
        return int(self.players[0].picked_up_items), int(self.players[1].picked_up_items)

    def close(self) -> None:
        self.env.close()

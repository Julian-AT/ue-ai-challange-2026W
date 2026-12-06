import gc
import time
from dataclasses import replace

from pommerman import agents

from .obs import own_obs, parse
from .params import Params
from .search import DOWN, LEFT, RIGHT, STOP, UP, Deadline, Searcher, choose, explain
from .tracker import Tracker


class Group187Agent(agents.BaseAgent):
    """Search agent: exact one-step joint simulation, survivability safety
    tiers, goal-directed item farming. A fresh object is created per game.

    `time_scale` shrinks time budgets to emulate a slower CPU in testing;
    `params` overrides tunables. The tournament uses the defaults.
    """

    def __init__(self, *args, time_scale: float = 1.0, params: Params | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.params = replace(params or Params(), time_scale=time_scale)
        self.tracker = Tracker()
        self._last_action = STOP
        self._last_pos: tuple[int, int] | None = None
        self._bounces = 0
        self.note: dict | None = None

    def act(self, obs, action_space):
        start = time.perf_counter()
        gc_was_enabled = gc.isenabled()
        gc.disable()
        try:
            return int(self._act(obs, start))
        except Exception:
            if self.params.strict:
                raise
            return STOP
        finally:
            if gc_was_enabled:
                gc.enable()

    def _act(self, obs, start: float) -> int:
        view = parse(own_obs(obs, self.agent_id), self.agent_id)
        self.tracker.update(view)
        self._count_bounce(view.pos)
        searcher = Searcher(view, self.tracker, self.params, Deadline(start, self.params))
        m = searcher.matrix()
        deep = None
        deeper: list[dict[int, int]] = []
        if searcher.in_contact():
            viable = searcher.viable(m)
            deep = searcher.deepen(m, viable)
            depth = 3
            last = time.perf_counter() - start
            while deep is not None and depth <= self.params.max_depth:
                if last * self.params.depth_growth > searcher.deadline.remaining():
                    break
                began = time.perf_counter()
                values = searcher.deepen_to(m, viable, depth)
                if values is None:
                    break
                deeper.append(values)
                last = time.perf_counter() - began
                depth += 1
        avoid = self._last_action if self._bounces >= self.params.bounce_limit else None
        action = choose(m, self.params, searcher, deep, avoid, deeper)
        self._last_action, self._last_pos = action, view.pos
        if self.params.notes:
            self.note = {
                "action": action,
                "depth": 2 + len(deeper) if deep is not None else 1,
                "contact": deep is not None,
                "hunting": searcher.hunting,
                "ms": round((time.perf_counter() - start) * 1000, 2),
                **explain(m, self.params, deep, deeper),
            }
        return action

    def _count_bounce(self, pos: tuple[int, int]) -> None:
        """Two deterministic agents can contest the same cell forever."""
        moved = self._last_action in (UP, DOWN, LEFT, RIGHT)
        if moved and pos == self._last_pos:
            self._bounces += 1
        else:
            self._bounces = 0

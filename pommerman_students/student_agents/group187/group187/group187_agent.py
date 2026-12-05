import gc
import time
from dataclasses import replace

from pommerman import agents

from .obs import own_obs, parse
from .params import Params
from .search import STOP, Deadline, Searcher, choose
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
        searcher = Searcher(view, self.tracker, self.params, Deadline(start, self.params))
        m = searcher.matrix()
        deep = searcher.deepen(m, searcher.viable(m)) if searcher.in_contact() else None
        return choose(m, self.params, searcher, deep)

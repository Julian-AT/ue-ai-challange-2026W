"""Opponent registry: builds agents from short spec strings.

Specs: simple, vsa, mcts, dqn, statue, random, frankfurt, eisenach, hakozaki,
jasek, group187, snap:<tag>. Our
agents accept parameter overrides as JSON after `@`, e.g.
`group187@{"beta": 0.3}` or `snap:s2@{"lam": 1.0}`.
`time_scale` emulates a slower CPU: time budgets are divided by it, so
3.4 on the M4 Pro approximates the tournament's i5-6400. Our agents run
strict: an exception reaches the match harness (recorded, move becomes
Stop) instead of the agent's own guard (move becomes Stop).
"""

import importlib
import json
import sys
import time
from pathlib import Path
from typing import Any

from pommerman import agents

MCTS_BUDGET_S = 0.45
SNAPSHOT_DIR = Path(__file__).parent / "snapshots"


class Statue(agents.BaseAgent):
    def act(self, obs: Any, action_space: Any) -> int:
        return 0


class TemplateMCTS(agents.BaseAgent):
    """The course heuristic_agent with a configurable wall-clock budget."""

    def __init__(self, budget_s: float) -> None:
        super().__init__()
        self.budget_s = budget_s

    def act(self, obs: Any, action_space: Any) -> int:
        from heuristic_agent.game_state import game_state_from_obs
        from heuristic_agent.mcts import MCTS
        from heuristic_agent.node import Node

        if isinstance(obs, tuple):
            obs = obs[0]
        root = Node(game_state_from_obs(obs), self.agent_id)
        tree = MCTS(action_space, self.agent_id, root.state)
        start = time.time()
        while time.time() - start < self.budget_s:
            tree.do_rollout(root)
        return int(tree.choose(root))


class TemplateDQN(agents.BaseAgent):
    """The course learning_agent, loaded without its `pkg_resources` import.

    The shipped module imports pkg_resources, which setuptools >= 81 removed.
    """

    def __init__(self) -> None:
        super().__init__()
        import torch
        from learning_agent import net_architecture, net_input

        torch.set_num_threads(1)

        model_file = Path(net_input.__file__).parent / "resources" / "model.pt"
        self._featurize = net_input.featurize_simple
        self._torch = torch
        self.model = net_architecture.DQN(board_size=11, num_boards=7, num_actions=6)
        self.model.load_state_dict(torch.load(model_file, map_location="cpu"))
        self.model.eval()

    def act(self, obs: Any, action_space: Any) -> int:
        if isinstance(obs, tuple):
            obs = obs[0]
        with self._torch.no_grad():
            return int(self.model(self._featurize(obs)).max(1)[1].item())


def _ours(package: str, overrides: dict[str, Any], time_scale: float) -> agents.BaseAgent:
    module = importlib.import_module(f"{package}.group187_agent")
    params = importlib.import_module(f"{package}.params").Params(strict=True, **overrides)
    return module.Group187Agent(time_scale=time_scale, params=params)


def _snapshot_package(tag: str) -> str:
    root = SNAPSHOT_DIR / tag
    if not root.is_dir():
        raise ValueError(
            f"unknown snapshot {tag!r}, create it with: python -m arena.snapshot {tag}"
        )
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    return f"g187_{tag}"


def make_agent(spec: str, time_scale: float = 1.0) -> agents.BaseAgent:
    name, _, overrides = spec.partition("@")
    params = json.loads(overrides) if overrides else {}
    if name.startswith("snap:"):
        return _ours(_snapshot_package(name.removeprefix("snap:")), params, time_scale)
    if name == "group187":
        return _ours("group187", params, time_scale)
    match name:
        case "simple":
            return agents.SimpleAgent()
        case "vsa":
            from very_simple_agent.very_simple_agent import VerySimpleAgent

            return VerySimpleAgent()
        case "mcts":
            return TemplateMCTS(MCTS_BUDGET_S / time_scale)
        case "dqn":
            return TemplateDQN()
        case "statue":
            return Statue()
        case "random":
            return agents.RandomAgent()
        case "frankfurt":
            from arena.frankfurt import Frankfurt

            return Frankfurt(threads=1)
        case "eisenach":
            from arena.eisenach import Eisenach

            return Eisenach(threads=1)
        case "hakozaki":
            from arena.docker_agent import Hakozaki

            return Hakozaki()
        case "jasek":
            from arena.docker_agent import Jasek

            return Jasek()
    raise ValueError(f"unknown agent spec {spec!r}")

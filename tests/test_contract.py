"""The submission package honours the course's conventions."""

import ast
import subprocess
import sys
from pathlib import Path

import pommerman
from pommerman import agents

from group187.group187_agent import Group187Agent
from group187.params import Params

ROOT = Path(__file__).parent.parent
STUDENT_AGENTS = ROOT / "pommerman_students/student_agents"
PACKAGE = STUDENT_AGENTS / "group187/group187"
ALLOWED_TOP_LEVEL = {"dataclasses", "gc", "time", "typing", "numpy", "pommerman", "collections"}


def test_package_imports_only_allowed_modules_and_relative_siblings():
    for path in PACKAGE.glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    continue
                names = [node.module or ""]
            else:
                continue
            for name in names:
                assert name.split(".")[0] in ALLOWED_TOP_LEVEL, f"{path.name} imports {name}"


def test_check_submission_passes():
    out = subprocess.run(
        [sys.executable, "check_submission.py", "--gn", "187"],
        cwd=STUDENT_AGENTS,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "seems to stick to the conventions" in out.stdout


def _env_with_us():
    us = Group187Agent(params=Params(strict=True))
    env = pommerman.make("PommeFFACompetition-v0", [us, agents.SimpleAgent()])
    obs, _ = env.reset(seed=3)
    return us, env, obs


def test_tuple_observation_and_plain_int():
    us, env, obs = _env_with_us()
    action = us.act(obs, env.action_space)
    assert type(action) is int
    assert 0 <= action <= 5


def test_dead_opponent_observation():
    us, env, obs = _env_with_us()
    own = dict(obs[0])
    board = own["board"].copy()
    board[board == 11] = 0
    own["board"] = board
    own["alive"] = (10,)
    assert type(us.act(own, env.action_space)) is int


def test_full_game_both_seats_no_exceptions():
    for seat in (0, 1):
        us = Group187Agent(params=Params(strict=True))
        players = [us, agents.SimpleAgent()] if seat == 0 else [agents.SimpleAgent(), us]
        env = pommerman.make("PommeFFACompetition-v0", players)
        obs, _ = env.reset(seed=11 + seat)
        done = False
        while not done:
            actions = [
                pl.act(obs[i], env.action_space) if pl.is_alive else 0
                for i, pl in enumerate(players)
            ]
            assert all(type(a) is int for a in actions)
            obs, _, terminated, truncated, _ = env.step(actions)
            done = terminated or truncated

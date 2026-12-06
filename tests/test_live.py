import json
import time
from pathlib import Path

import pommerman
from learning_agent import net_input
from pommerman import agents

from arena import live
from arena.dqn_numpy import export_weights
from arena.live import LiveGame, set_start, start_state
from arena.match import play_game
from arena.replay import frames, start


def test_live_game_equals_the_arena_game_and_its_replay():
    specs = ('group187@{"soft_ms": 1e6}', "simple")
    game = LiveGame(specs, 9, notes=True)
    shown = [game.frame()]
    while not game.done:
        game.step()
        shown.append(game.frame())
        note = game.notes()[0]
        assert note is None or note["action"] == int(game.sent[0][-1])
    game.close()
    played = play_game(specs, 9, record=True)
    assert ("".join(game.sent[0]), "".join(game.sent[1])) == played.actions
    assert played.actions is not None
    assert shown == list(frames(9, played.actions))


def test_numpy_dqn_plays_in_the_browser_factory(tmp_path, monkeypatch):
    weights = tmp_path / "dqn.npz"
    export_weights(Path(net_input.__file__).parent / "resources" / "model.pt", weights)
    monkeypatch.setattr(live, "DQN_WEIGHTS", weights)
    game = LiveGame(("dqn", "statue"), 2, factory=live.browser_agent)
    for _ in range(20):
        actions = game.step()
        assert 0 <= actions[0] < 6
    assert game.errors == [None, None]
    game.close()


def test_set_start_restores_a_recorded_board():
    recorded = start(5)
    env = pommerman.make("PommeFFACompetition-v0", [agents.BaseAgent(), agents.BaseAgent()])
    env.reset(seed=6)
    assert start_state(env) != recorded
    set_start(env, recorded)
    assert start_state(env) == recorded
    env.close()


def test_frames_are_plain_json():
    game = LiveGame(("simple", "simple"), 4)
    while not game.done and game.steps < 60:
        game.step()
    text = json.dumps(game.frame())
    assert json.loads(text) == game.frame()
    game.close()


class _Slow(agents.BaseAgent):
    def act(self, obs, action_space):
        time.sleep(0.003)
        return 5


class _SlowExempt(_Slow):
    exempt_from_limit = True


def test_only_exempt_agents_keep_moves_over_the_limit():
    made = iter([_Slow(), _SlowExempt()])
    game = LiveGame(("slow", "exempt"), 3, time_scale=1000, factory=lambda spec, scale: next(made))
    game.step()
    game.close()
    assert [game.sent[0][-1], game.sent[1][-1]] == ["0", "5"]
    assert game.overruns == [1, 0]

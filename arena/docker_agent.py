"""Past competition entries that only exist as Docker images, as sparring partners.

Dev only. Each image serves the playground's DockerAgentRunner (Flask on port
10080). The images are amd64, so on Apple silicon they run emulated and their
moves are slower than on the hardware they were built for. An agent whose
search does not fit the limit under emulation plays exempt from it; its move
times are still recorded, and so are its moves over the limit.

Starting a container takes seconds, so each worker process keeps its
containers and hands them to new games. The runner accepts one init per
container; between games it gets `episode_end`, as from the competition
harness. A container exits when its `docker run` loses stdin, i.e. when the
process that started it dies, however it dies.
"""

import http.client
import itertools
import json
import os
import subprocess
import time
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from typing import Any, ClassVar

import numpy as np
from pommerman import agents

PORT = 10080
READY_TIMEOUT_S = 180.0
_names = itertools.count()


def _plain(x: Any) -> Any:
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, Enum):
        return x.value
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(f"cannot encode {type(x).__name__}")


def as_team_game(obs: dict[str, Any]) -> dict[str, Any]:
    """The 2018 and 2019 entries only know team games. A 1v1 becomes a team game
    whose teammates (agents 12 and 13, never on the board) are already dead."""
    me = int(obs["board"][tuple(obs["position"])])
    mate = 10 + (me - 10 + 2) % 4
    return obs | {"teammate": mate, "enemies": [e for e in range(10, 14) if e not in (me, mate)]}


@dataclass
class _Container:
    process: subprocess.Popen[bytes]
    port: int
    initialized: bool = False

    def post(self, route: str, body: dict[str, Any], timeout: float) -> Any:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            conn.request("POST", route, json.dumps(body), {"Content-Type": "application/json"})
            response = conn.getresponse()
            data = response.read()
            if response.status != 200:
                raise RuntimeError(f"{route}: HTTP {response.status}")
            return json.loads(data)
        finally:
            conn.close()


def _host_port(name: str) -> int:
    out = subprocess.run(
        ["docker", "port", name, str(PORT)], capture_output=True, text=True, check=True
    ).stdout
    return int(out.splitlines()[0].rsplit(":", 1)[1])


def _start(image: str, command: str) -> _Container:
    name = f"g187-{image.rsplit('/', 1)[-1]}-{os.getpid()}-{next(_names)}"
    process = subprocess.Popen(
        [
            *("docker", "run", "--rm", "-i", "--name", name, "--platform", "linux/amd64"),
            *("--cpus", "2", "--memory", "1500m", "-p", f"127.0.0.1::{PORT}"),
            *("--entrypoint", "sh", image, "-c", command),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + READY_TIMEOUT_S
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"container {name} exited with {process.returncode}")
        try:
            container = _Container(process, _host_port(name))
            conn = http.client.HTTPConnection("127.0.0.1", container.port, timeout=2)
            conn.request("GET", "/ping")
            if conn.getresponse().status == 200:
                return container
        except (subprocess.CalledProcessError, OSError, IndexError, ValueError):
            pass
        time.sleep(1)
    process.kill()
    raise TimeoutError(f"container {name} not ready after {READY_TIMEOUT_S:.0f} s")


_idle: defaultdict[str, list[_Container]] = defaultdict(list)


class DockerAgent(agents.BaseAgent):
    """`command` must end the agent's servers once stdin closes."""

    image: ClassVar[str]
    command: ClassVar[str]
    exempt_from_limit = False

    def __init__(self) -> None:
        super().__init__()
        idle = _idle[self.image]
        self._container = idle.pop() if idle else _start(self.image, self.command)

    def init_agent(self, id_: int, game_type: Any) -> None:
        super().init_agent(id_, game_type)
        if self._container.initialized:
            return
        body = {"id": json.dumps(id_), "game_type": json.dumps(_plain(game_type))}
        self._container.post("/init_agent", body, 60)
        self._container.initialized = True

    def observe(self, obs: dict[str, Any]) -> dict[str, Any]:
        return as_team_game(obs)

    def act(self, obs: Any, action_space: Any) -> int:
        if isinstance(obs, tuple):
            obs = obs[0]
        body = {
            "obs": json.dumps(self.observe(obs), default=_plain),
            "action_space": json.dumps(int(action_space.n)),
        }
        action = self._container.post("/action", body, 60)["action"]
        return int(action[0] if isinstance(action, list) else action)

    def shutdown(self) -> None:
        """A container that cannot end its episode is dead or wedged: drop it, so
        the next game starts a fresh one instead of the whole run failing."""
        try:
            self._container.post("/episode_end", {"reward": json.dumps(0)}, 60)
        except (RuntimeError, OSError):
            self._container.process.kill()
            return
        _idle[self.image].append(self._container)


class Hakozaki(DockerAgent):
    """IBM's HakozakiJunctions, winner of the NeurIPS 2018 team competition.

    The official `multiagentlearning/hakozakijunctions` is no longer pullable;
    `takumaynd/hakozakijunctions-notest` is a 2019 re-upload (IBM's
    BBMServer.jar behind the Flask runner). Its search does a fixed amount of
    work instead of watching the clock: about 180 ms per move emulated, so it
    plays exempt from the limit.
    """

    image = "takumaynd/hakozakijunctions-notest"
    exempt_from_limit = True
    # The image's run.sh asks for a 10 GB heap; ours caps it.
    command = (
        "java -Xmx1g -jar /BBMServer/BBMServer.jar >/dev/null 2>&1 & sleep 5; "
        "python3.6 /BBMServer/tt_agent_server.py >/dev/null 2>&1 & cat >/dev/null"
    )


class Jasek(DockerAgent):
    """Paul Jasek's agent, 2nd at the NeurIPS 2019 team radio competition.

    IMPALA with population-based training (TensorFlow 1.14), built by
    `arena/jasek_build.sh` from the author's repository and weights. It sends
    radio messages to its teammate; with the teammate dead it hears none.
    """

    image = "g187/jasek"
    command = "cd /agent && python run.py >/dev/null 2>&1 & cat >/dev/null"

    def observe(self, obs: dict[str, Any]) -> dict[str, Any]:
        return as_team_game(obs) | {"message": [0, 0]}

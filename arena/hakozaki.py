"""IBM's HakozakiJunctions (NeurIPS 2018 team competition winner) as a sparring partner.

Dev only. The official image `multiagentlearning/hakozakijunctions` is no longer
pullable; `takumaynd/hakozakijunctions-notest` is a 2019 re-upload of it (IBM's
BBMServer.jar behind the playground's Flask agent server). It is amd64, so on
Apple silicon it runs emulated and its moves are slower than on the hardware
it was built for. Its search does a fixed amount of work instead of watching
the clock, so it plays exempt from the move limit at full 2018 strength, and
its recorded move times are those of the emulation.

Starting the JVM takes seconds, so each worker process keeps its containers
and hands them to new games. A container exits when its `docker run` loses
stdin, i.e. when the process that started it dies, however it dies.
"""

import http.client
import itertools
import json
import os
import subprocess
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any

import numpy as np
from pommerman import agents

IMAGE = "takumaynd/hakozakijunctions-notest"
PORT = 10080
READY_TIMEOUT_S = 180.0
# The image's run.sh asks for a 10 GB heap and keeps the JVM in the background
# forever; ours caps the heap and ends both servers when stdin closes.
COMMAND = (
    "java -Xmx1g -jar /BBMServer/BBMServer.jar >/dev/null 2>&1 & sleep 5; "
    "python3.6 /BBMServer/tt_agent_server.py >/dev/null 2>&1 & cat >/dev/null"
)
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
    """The Java search only knows team games: it indexes its teammate as
    `teammate - 10`. A 1v1 becomes a team game whose teammates (agents 12 and
    13, never on the board) are already dead."""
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


def _start() -> _Container:
    name = f"g187-hakozaki-{os.getpid()}-{next(_names)}"
    process = subprocess.Popen(
        [
            *("docker", "run", "--rm", "-i", "--name", name, "--platform", "linux/amd64"),
            *("--cpus", "2", "--memory", "1500m", "-p", f"127.0.0.1::{PORT}"),
            *(IMAGE, "sh", "-c", COMMAND),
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


_idle: list[_Container] = []


class Hakozaki(agents.BaseAgent):
    exempt_from_limit = True

    def __init__(self) -> None:
        super().__init__()
        self._container = _idle.pop() if _idle else _start()

    def init_agent(self, id_: int, game_type: Any) -> None:
        """The bridge in the image accepts one init per container; the Java side
        reads its own id off the board, so a reused container needs none."""
        super().init_agent(id_, game_type)
        if self._container.initialized:
            return
        body = {"id": json.dumps(id_), "game_type": json.dumps(_plain(game_type))}
        self._container.post("/init_agent", body, 30)
        self._container.initialized = True

    def act(self, obs: Any, action_space: Any) -> int:
        if isinstance(obs, tuple):
            obs = obs[0]
        body = {
            "obs": json.dumps(as_team_game(obs), default=_plain),
            "action_space": json.dumps(int(action_space.n)),
        }
        return int(self._container.post("/action", body, 30)["action"])

    def shutdown(self) -> None:
        """Ends the episode the way the competition harness did, then frees the container."""
        self._container.post("/episode_end", {"reward": json.dumps(0)}, 30)
        _idle.append(self._container)

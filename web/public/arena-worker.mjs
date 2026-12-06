// Runs the arena's Python game loop (arena/live.py) in the browser via Pyodide.
// Served as a static file so the bundler leaves the CDN import alone.

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";

const SETUP = `
import json, sys, types
sys.modules["pyglet"] = types.ModuleType("pyglet")
mp = types.ModuleType("_multiprocessing")
mp.SemLock = type("SemLock", (), {})
mp.sem_unlink = None
sys.modules["_multiprocessing"] = mp
sys.path[:0] = ["/bundle/course", "/bundle/agents", "/bundle/g187", "/bundle/repo"]

import pommerman
from pommerman import agents
from arena import live

game = None


def _dump(value):
    return json.dumps(value, default=float)


def new_game(specs, seed, time_scale):
    global game
    if game is not None:
        game.close()
    game = live.LiveGame(tuple(specs), seed, time_scale, notes=True, factory=live.browser_agent)
    return _dump({"frame": game.frame(), "notes": game.notes(), "ms": [0, 0], "actions": None})


def step_game():
    actions = game.step()
    return _dump(
        {"frame": game.frame(), "notes": game.notes(), "ms": game.last_ms, "actions": actions}
    )


def replay(start, actions):
    env = pommerman.make("PommeFFACompetition-v0", [agents.BaseAgent(), agents.BaseAgent()])
    env.reset(seed=0)
    live.set_start(env, start)
    frames = [live.frame(env) | {"done": False}]
    for a, b in zip(actions[0], actions[1], strict=True):
        _, _, terminated, truncated, _ = env.step([int(a), int(b)])
        frames.append(live.frame(env) | {"done": bool(terminated or truncated)})
    env.close()
    return _dump(frames)
`;

let py = null;

async function boot() {
  const started = performance.now();
  const { loadPyodide } = await import(`${PYODIDE}pyodide.mjs`);
  py = await loadPyodide({ indexURL: PYODIDE });
  post({ type: "progress", text: "Loading numpy" });
  await py.loadPackage(["numpy", "micropip", "pillow", "click", "ruamel-yaml"]);
  post({ type: "progress", text: "Installing gymnasium" });
  const micropip = py.pyimport("micropip");
  await micropip.install(["gymnasium==0.29.1", "jsonmerge==1.9.2"]);
  post({ type: "progress", text: "Loading agents" });
  const zip = await fetch("/py/bundle.zip");
  if (!zip.ok) throw new Error(`bundle.zip: HTTP ${zip.status}`);
  py.unpackArchive(await zip.arrayBuffer(), "zip", { extractDir: "/bundle" });
  await py.runPythonAsync(SETUP);
  post({ type: "ready", ms: Math.round(performance.now() - started) });
}

function post(message) {
  self.postMessage(message);
}

function call(name, ...args) {
  const fn = py.globals.get(name);
  try {
    return JSON.parse(fn(...args.map((a) => py.toPy(a))));
  } finally {
    fn.destroy();
  }
}

const ready = boot().catch((error) => post({ type: "error", text: String(error) }));

self.onmessage = async ({ data }) => {
  await ready;
  if (!py) return;
  try {
    if (data.type === "new") {
      post({
        type: "state",
        id: data.id,
        ...call("new_game", data.specs, data.seed, data.timeScale),
      });
    } else if (data.type === "step") {
      post({ type: "state", id: data.id, ...call("step_game") });
    } else if (data.type === "replay") {
      post({ type: "replay", id: data.id, frames: call("replay", data.start, data.actions) });
    }
  } catch (error) {
    post({ type: "error", id: data.id, text: String(error) });
  }
};

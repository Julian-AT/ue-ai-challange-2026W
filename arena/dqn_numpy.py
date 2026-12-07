"""The course DQN agent without torch, so it runs in the browser (Pyodide).

Same input planes as `learning_agent.net_input._featurize_simple` and the
same network as `learning_agent.net_architecture.DQN`; weights come from the
shipped `model.pt`, converted once with `export_weights` (needs torch).
"""

from pathlib import Path
from typing import Any

import numpy as np
from pommerman import agents

LAYERS = ("conv.0", "conv.2", "conv.4", "value_head.0", "value_head.2")


def featurize(obs: dict[str, Any]) -> np.ndarray:
    board = obs["board"]
    size = len(board)
    position = np.zeros((size, size), dtype=np.float32)
    position[obs["position"][0], obs["position"][1]] = 1.0
    enemy = obs["enemies"][0]
    enemy_value = enemy.value if hasattr(enemy, "value") else enemy
    return np.stack(
        (
            board.astype(np.float32),
            obs["bomb_blast_strength"].astype(np.float32),
            obs["bomb_life"].astype(np.float32),
            obs["bomb_moving_direction"].astype(np.float32),
            obs["flame_life"].astype(np.float32),
            position,
            np.where(board == enemy_value, 1.0, 0.0).astype(np.float32),
        )
    )


def conv3x3(x: np.ndarray, weight: np.ndarray, bias: np.ndarray) -> np.ndarray:
    """Stride 1, padding 1. x: (C, H, W), weight: (O, C, 3, 3)."""
    c, h, w = x.shape
    padded = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    patches = np.empty((c, 3, 3, h, w), dtype=x.dtype)
    for dy in range(3):
        for dx in range(3):
            patches[:, dy, dx] = padded[:, dy : dy + h, dx : dx + w]
    out = np.tensordot(weight, patches, axes=([1, 2, 3], [0, 1, 2]))
    return out + bias[:, None, None]


def q_values(features: np.ndarray, w: dict[str, np.ndarray]) -> np.ndarray:
    x = features
    for name in LAYERS[:3]:
        x = np.maximum(conv3x3(x, w[f"{name}.weight"], w[f"{name}.bias"]), 0.0)
    x = x.reshape(-1)
    x = np.maximum(w["value_head.0.weight"] @ x + w["value_head.0.bias"], 0.0)
    return w["value_head.2.weight"] @ x + w["value_head.2.bias"]


def export_weights(model_file: Path, out: Path) -> None:
    import torch

    state = torch.load(model_file, map_location="cpu")
    np.savez_compressed(out, **{k: v.numpy().astype(np.float32) for k, v in state.items()})


class NumpyDQN(agents.BaseAgent):
    def __init__(self, weights: Path) -> None:
        super().__init__()
        with np.load(weights) as data:
            self.weights = {k: data[k] for k in data.files}

    def act(self, obs: Any, action_space: Any) -> int:
        if isinstance(obs, tuple):
            obs = obs[0]
        return int(np.argmax(q_values(featurize(obs), self.weights)))

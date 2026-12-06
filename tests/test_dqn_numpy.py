"""The torch-free DQN must reproduce the course network on real observations."""

from pathlib import Path

import numpy as np
import torch
from learning_agent import net_architecture, net_input

from arena.dqn_numpy import export_weights, featurize, q_values
from tests.corpus import play

MODEL = Path(net_input.__file__).parent / "resources" / "model.pt"


def test_q_values_match_torch(tmp_path):
    out = tmp_path / "dqn.npz"
    export_weights(MODEL, out)
    with np.load(out) as data:
        weights = {k: data[k] for k in data.files}
    model = net_architecture.DQN(board_size=11, num_boards=7, num_actions=6)
    model.load_state_dict(torch.load(MODEL, map_location="cpu"))
    model.eval()
    checked = 0
    for step in list(play(("simple", "simple"), 0))[:80]:
        obs = step.obs[0]
        assert np.array_equal(featurize(obs), net_input._featurize_simple(obs))
        with torch.no_grad():
            expected = model(net_input.featurize_simple(obs)).numpy()[0]
        got = q_values(featurize(obs), weights)
        np.testing.assert_allclose(got, expected, rtol=1e-4, atol=1e-5)
        assert int(np.argmax(got)) == int(np.argmax(expected))
        checked += 1
    assert checked >= 50

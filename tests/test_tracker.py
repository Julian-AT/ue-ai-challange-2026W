"""Tracker estimates of the opponent against the engine's truth."""

from group187.obs import parse
from group187.tracker import OPP, Tracker
from tests.corpus import play


def run_tracker(specs: tuple[str, str], seeds: range):
    """Yields (tracker, truth after the step) for seat 0 watching seat 1."""
    for seed in seeds:
        tracker = Tracker()
        for step in play(specs, seed):
            if not step.before.agents[0].is_alive:
                break
            tracker.update(parse(step.obs[0], 0))
            yield tracker, step.before


def test_upper_bounds_never_below_truth_and_mostly_exact():
    total = exact = 0
    for tracker, truth in run_tracker(("simple", "simple"), range(6)):
        opp = truth.agents[1]
        if not opp.is_alive:
            continue
        owned = sum(1 for b in truth.bombs if b.bomber.agent_id == 1)
        capacity = opp.ammo + owned
        o = tracker.opp
        assert o.strength_hi >= opp.blast_strength
        assert o.ammo_hi >= capacity
        assert o.kick_hi or not opp.can_kick
        total += 1
        exact += (o.strength_hi, o.ammo_hi, o.kick_hi) == (
            opp.blast_strength,
            capacity,
            opp.can_kick,
        )
    assert total > 500
    assert exact / total > 0.95


def test_bomb_owners_match_truth():
    total = right = 0
    for tracker, truth in run_tracker(("simple", "simple"), range(4)):
        for b in truth.bombs:
            known = tracker.owner(b.position)
            if known == -1:
                continue
            total += 1
            right += known == (OPP if b.bomber.agent_id == 1 else 0)
    assert total > 100
    assert right == total


def test_item_belief_stays_a_probability():
    for tracker, truth in run_tracker(("simple", "simple"), range(2)):
        p = tracker.p_item(truth.board)
        assert 0.0 <= p <= 1.0


def test_ablation_modes_bracket_the_expected_estimate():
    for tracker, truth in run_tracker(("simple", "simple"), range(2)):
        observed = tracker.opp_estimate(truth.board, "observed")
        expected = tracker.opp_estimate(truth.board, "expected")
        worst = tracker.opp_estimate(truth.board, "max")
        for low, mid, high in zip(observed, expected, worst, strict=True):
            assert low <= mid <= high

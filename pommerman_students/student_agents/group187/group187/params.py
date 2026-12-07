"""Every tunable of the agent. Defaults are the shipped values."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Params:
    time_scale: float = 1.0
    soft_ms: float = 250.0
    strict: bool = False
    notes: bool = False

    horizon: int = 12
    k_defend: int = 3
    k_attack: int = 1
    theta: int = 42

    beta: float = 0.1389
    win: float = 1.0
    lam: float = 0.6
    double_death: float = -0.25

    goal_scale: float = 0.0187
    gamma: float = 0.824
    item_value: float = 1.0
    kick_bonus: float = 1.5
    ammo_bonus: float = 0.8
    range_bonus: float = 0.6
    bomb_spot_discount: float = 0.2481
    burn_item_penalty: float = 1.0
    room_weight: float = 0.002
    room_cap: int = 60

    contact_dist: int = 5
    max_depth: int = 4
    depth_growth: float = 6.0
    forced_kill_value: float = 0.5207
    kill_depth: int = 2

    trap_weight: float = 0.0416
    trap_cap: int = 600
    kill_value: float = 0.3495
    approach_value: float = 0.2915
    hunt_start: int = 521
    hunt_trap_boost: float = 3.9972
    farm_floor: float = 0.05
    bounce_limit: int = 2
    territory_weight: float = 0.0

    goal_scale_far: float = -1.0
    gamma_far: float = -1.0
    bomb_spot_discount_far: float = 0.8

    opp_stats: str = "expected"
    item_prior: float = -1.0


def far(p: Params) -> Params:
    """Farming weights for when the opponent is out of contact range.

    A negative `*_far` value keeps the normal weight.
    """
    changes = {
        name: value
        for name, value in (
            ("goal_scale", p.goal_scale_far),
            ("gamma", p.gamma_far),
            ("bomb_spot_discount", p.bomb_spot_discount_far),
        )
        if value >= 0
    }
    return replace(p, **changes) if changes else p


def with_overrides(p: Params, overrides: dict[str, float]) -> Params:
    return replace(p, **overrides)

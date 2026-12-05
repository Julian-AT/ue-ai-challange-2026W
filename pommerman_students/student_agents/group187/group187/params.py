"""Every tunable of the agent. Defaults are the shipped values."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Params:
    time_scale: float = 1.0
    soft_ms: float = 250.0
    strict: bool = False

    horizon: int = 12
    k_defend: int = 3
    k_attack: int = 1
    theta: int = 26

    beta: float = 0.1
    win: float = 1.0
    lam: float = 0.6
    double_death: float = -0.25

    goal_scale: float = 0.02
    gamma: float = 0.9
    item_value: float = 1.0
    kick_bonus: float = 1.5
    ammo_bonus: float = 0.8
    range_bonus: float = 0.6
    bomb_spot_discount: float = 0.6
    burn_item_penalty: float = 1.0
    room_weight: float = 0.002
    room_cap: int = 60

    contact_dist: int = 5
    max_depth: int = 4
    depth_growth: float = 6.0
    forced_kill_value: float = 0.8

    trap_weight: float = 0.1
    trap_cap: int = 600
    kill_value: float = 0.5
    approach_value: float = 0.15
    hunt_start: int = 400
    hunt_trap_boost: float = 2.0
    farm_floor: float = 0.05
    bounce_limit: int = 2


def with_overrides(p: Params, overrides: dict[str, float]) -> Params:
    return replace(p, **overrides)

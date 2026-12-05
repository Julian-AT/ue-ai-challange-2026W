"""Group 187 agent. Farms hidden power-ups, and only bombs when an escape exists."""

from pommerman import agents
from pommerman.constants import DEFAULT_BLAST_STRENGTH, Action

from . import search
from .safety import REVERSE, World


def _unwrap(obs):
    # check_submission passes the tuple of per-agent observations.
    # A live game passes one agent's dict.
    if isinstance(obs, tuple):
        obs = obs[0]
    if isinstance(obs, tuple):
        obs = obs[0]
    return obs


class Group187Agent(agents.BaseAgent):
    """Collect power-ups first. Survive every bomb we place. Attack only late."""

    def __init__(self, *args, **kwargs):
        super(Group187Agent, self).__init__(*args, **kwargs)
        self._max_ammo = 1
        self._prev_pos = None
        self._last_action = None
        self._failed = set()

    def act(self, obs, action_space):
        obs = _unwrap(obs)
        step = int(obs.get("step_count", 0))
        ammo = int(obs["ammo"])
        if step == 0:
            self._max_ammo = max(1, ammo)
            self._prev_pos = None
            self._last_action = None
            self._failed = set()
        elif ammo > self._max_ammo:
            self._max_ammo = ammo

        blast = int(obs["blast_strength"])
        kick = 1 if obs["can_kick"] else 0
        # Ammo drops while a bomb is ticking, so remember the best ammo seen.
        items = (self._max_ammo - 1) + (blast - DEFAULT_BLAST_STRENGTH) + kick
        world = World(obs)

        safe_here = world.can_wait(world.pos[0], world.pos[1], 0)
        if not safe_here:
            # Any future blast, including one we just placed. Leave before farming.
            # Skip the move that would undo last step when another shelter is
            # equally close, otherwise two blast cells point at each other.
            avoid = ()
            if self._prev_pos is not None and self._prev_pos != world.pos:
                reverse = REVERSE.get(self._last_action)
                if reverse is not None:
                    avoid = (reverse,)
            action = world.escape_action(avoid)
            blocked = (
                action is not None
                and self._prev_pos == world.pos
                and action == self._last_action
            )
            if action is None or blocked:
                dodge = world.dodge(() if action is None else (action,))
                if dodge is not None:
                    action = dodge
            if action is None:
                action = Action.Stop.value
        else:
            action = search.pickup_action(world)
            if action is None:
                action = search.farm_action(world, items, step)
            if action is None:
                action = search.attack_action(world, items, step)
            if action is None:
                action = search.wander_action(world)
            if action is not None and search.is_trap_step(world, action):
                action = None
            # Sitting still with nothing to open is how a corner becomes a trap.
            # A bomb on a one-exit cell is still allowed: farm already proved an escape.
            if action is None:
                reposition = search.reposition_action(world)
                if reposition is not None:
                    action = reposition
            if action is None:
                action = Action.Stop.value

        # A move that did not change our position failed, usually because the
        # opponent tried to swap cells. Skip it once. If it is the only way
        # out of a corner, retry it: banning it forever is how we sit and die.
        if self._prev_pos != world.pos:
            self._failed = set()
        elif self._last_action not in (None, Action.Stop.value, Action.Bomb.value):
            self._failed.add(self._last_action)
        if safe_here and action in self._failed:
            alternative = world.other_step(self._failed)
            if alternative == Action.Stop.value:
                self._failed.discard(action)
            else:
                action = alternative

        self._prev_pos = world.pos
        self._last_action = int(action)
        return int(action)


def _or_stop(action):
    if action is None:
        return Action.Stop.value
    return int(action)

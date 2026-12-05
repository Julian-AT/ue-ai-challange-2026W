"""Time-aware blast map and safe navigation for the group 187 agent.

Bomb timing matches the engine. A bomb is created with life 10 and ticked at
the end of the step, after agents have moved, so an observed life of L explodes
at the end of step L. Flames then stay up for the explosion step and two more
steps. A newly placed bomb therefore explodes on step 10.
"""

from collections import deque

import numpy as np

from pommerman.constants import Action, Item

HORIZON = 22
# Lethal through the explosion step and the two following steps.
FLAME_TAIL = 2
MOVE_ACTIONS = (
    Action.Stop.value,
    Action.Up.value,
    Action.Down.value,
    Action.Left.value,
    Action.Right.value,
)
DELTAS = {
    Action.Up.value: (-1, 0),
    Action.Down.value: (1, 0),
    Action.Left.value: (0, -1),
    Action.Right.value: (0, 1),
}
POWERUPS = (Item.ExtraBomb.value, Item.IncrRange.value, Item.Kick.value)


def next_pos(r, c, action):
    delta = DELTAS.get(action)
    if delta is None:
        return r, c
    return r + delta[0], c + delta[1]


REVERSE = {
    Action.Up.value: Action.Down.value,
    Action.Down.value: Action.Up.value,
    Action.Left.value: Action.Right.value,
    Action.Right.value: Action.Left.value,
}


def static_blast(board, pos, strength):
    """Cells a bomb at pos would hit on the board as it looks right now.

    Wood is included and stops the ray. Rigid stops the ray and is not included.
    The bomb cell itself is included, because the engine marks it via the down ray.
    """
    r, c = pos
    n = len(board)
    cells = [(r, c)]
    strength = int(strength)
    for dr, dc in DELTAS.values():
        for dist in range(1, strength):
            rr = r + dr * dist
            cc = c + dc * dist
            if rr < 0 or cc < 0 or rr >= n or cc >= n:
                break
            val = int(board[rr, cc])
            if val == Item.Rigid.value:
                break
            cells.append((rr, cc))
            if val == Item.Wood.value:
                break
    return cells


class _Bomb:
    __slots__ = ("positions", "life", "strength")

    def __init__(self, positions, life, strength):
        self.positions = positions
        self.life = life
        self.strength = strength


class World:
    """One observation, plus the blasts that follow from it."""

    def __init__(self, obs, extra_bomb=None):
        self.obs = obs
        self.board = np.array(obs["board"], dtype=np.int16)
        self.n = int(self.board.shape[0])
        position = obs["position"]
        self.pos = (int(position[0]), int(position[1]))
        self.ammo = int(obs["ammo"])
        self.blast_strength = int(obs["blast_strength"])
        self.can_kick = bool(obs["can_kick"])
        self.flame = np.array(obs["flame_life"], dtype=np.int16)
        self.bomb_blast = np.array(obs["bomb_blast_strength"])
        self.bomb_life = np.array(obs["bomb_life"])
        self.bomb_moving = np.array(obs["bomb_moving_direction"])

        enemy_ids = set()
        for enemy in obs["enemies"]:
            value = int(enemy.value if hasattr(enemy, "value") else enemy)
            if value >= Item.Agent0.value:
                enemy_ids.add(value)
        self.enemy = None
        if enemy_ids:
            locs = np.where(np.isin(self.board, list(enemy_ids)))
            if len(locs[0]):
                self.enemy = (int(locs[0][0]), int(locs[1][0]))

        self.powerups = []
        for value in POWERUPS:
            locs = np.where(self.board == value)
            for r, c in zip(locs[0], locs[1]):
                self.powerups.append((int(r), int(c), int(value)))

        self.danger = np.zeros((HORIZON + 1, self.n, self.n), dtype=bool)
        self.destroyed_at = np.full((self.n, self.n), -1, dtype=np.int16)
        self.bombs = []
        self.explode_at = []
        self._build_bombs(extra_bomb)
        self._mark_flames()
        self._resolve_explosions()
        self._graph = None
        self._safe_graph = None

    def _in_bounds(self, r, c):
        return 0 <= r < self.n and 0 <= c < self.n

    def _bomb_can_enter(self, r, c):
        if not self._in_bounds(r, c):
            return False
        val = int(self.board[r, c])
        if val in (Item.Rigid.value, Item.Wood.value) or val in POWERUPS:
            return False
        return True

    def _build_bombs(self, extra_bomb):
        locs = np.where(self.bomb_blast > 0)
        for r, c in zip(locs[0], locs[1]):
            r = int(r)
            c = int(c)
            life = max(1, int(self.bomb_life[r, c]))
            strength = max(2, int(self.bomb_blast[r, c]))
            direction = int(self.bomb_moving[r, c])
            positions = self._project(r, c, direction, life)
            self.bombs.append(_Bomb(positions, life, strength))
        if extra_bomb is not None:
            (r, c), strength = extra_bomb
            life = 10
            positions = [(int(r), int(c))] * (life + 1)
            self.bombs.append(_Bomb(positions, life, int(strength)))

    def _project(self, r, c, direction, life):
        positions = [(r, c)]
        for _ in range(life):
            if direction in DELTAS and self._bomb_can_enter(
                r + DELTAS[direction][0], c + DELTAS[direction][1]
            ):
                r += DELTAS[direction][0]
                c += DELTAS[direction][1]
            else:
                direction = 0
            positions.append((r, c))
        return positions

    def _mark_flames(self):
        """Observed flame_life is engine life + 1. Life 0 is gone before we move."""
        locs = np.where(self.flame > 0)
        for r, c in zip(locs[0], locs[1]):
            life = int(self.flame[r, c]) - 1
            if life >= 1:
                end = min(HORIZON, life)
                self.danger[1:end + 1, int(r), int(c)] = True

    def _flame_triggers(self, r, c):
        return int(self.flame[r, c]) >= 2

    def _blast_at(self, pos, strength, t, destroyed):
        r, c = pos
        cells = [(r, c)]
        for dr, dc in DELTAS.values():
            for dist in range(1, int(strength)):
                rr = r + dr * dist
                cc = c + dc * dist
                if not self._in_bounds(rr, cc):
                    break
                val = int(self.board[rr, cc])
                if val == Item.Rigid.value:
                    break
                gone = (
                    val == Item.Wood.value
                    and destroyed[rr, cc] >= 0
                    and destroyed[rr, cc] < t
                )
                cells.append((rr, cc))
                if val == Item.Wood.value and not gone:
                    break
        return cells

    def _resolve_explosions(self):
        n = len(self.bombs)
        explode_at = [bomb.life for bomb in self.bombs]
        for i, bomb in enumerate(self.bombs):
            if self._flame_triggers(*bomb.positions[0]):
                explode_at[i] = 1
            for k in range(1, bomb.life + 1):
                pr, pc = bomb.positions[k]
                if k <= HORIZON and self.danger[k, pr, pc]:
                    explode_at[i] = min(explode_at[i], k)
                    break

        blasts = [[] for _ in range(n)]
        changed = True
        while changed:
            changed = False
            destroyed = np.full((self.n, self.n), -1, dtype=np.int16)
            order = sorted(range(n), key=lambda i: explode_at[i])
            for i in order:
                t = explode_at[i]
                pos = self.bombs[i].positions[min(t, self.bombs[i].life)]
                cells = self._blast_at(pos, self.bombs[i].strength, t, destroyed)
                blasts[i] = cells
                for rr, cc in cells:
                    if int(self.board[rr, cc]) == Item.Wood.value and destroyed[rr, cc] < 0:
                        destroyed[rr, cc] = t
            for i in order:
                t = explode_at[i]
                hit = set(blasts[i])
                for j, bomb in enumerate(self.bombs):
                    if explode_at[j] <= t:
                        continue
                    if bomb.positions[min(t, bomb.life)] in hit:
                        explode_at[j] = t
                        changed = True

        self.explode_at = explode_at
        self.destroyed_at = np.full((self.n, self.n), -1, dtype=np.int16)
        for i, bomb in enumerate(self.bombs):
            t = explode_at[i]
            if t > HORIZON:
                continue
            for rr, cc in blasts[i]:
                end = min(HORIZON, t + FLAME_TAIL)
                if t <= end:
                    self.danger[t:end + 1, rr, cc] = True
                if int(self.board[rr, cc]) == Item.Wood.value:
                    prev = int(self.destroyed_at[rr, cc])
                    if prev < 0 or t < prev:
                        self.destroyed_at[rr, cc] = t

    def lethal(self, r, c, k):
        if k <= 0 or k > HORIZON:
            return False
        return bool(self.danger[k, r, c])

    def can_wait(self, r, c, k):
        return not bool(self.danger[k:, r, c].any())

    def urgent(self):
        r, c = self.pos
        limit = min(HORIZON, 3)
        return bool(self.danger[1:limit + 1, r, c].any())

    def _occupying_bomb(self, r, c, k):
        for i, bomb in enumerate(self.bombs):
            if self.explode_at[i] > k and bomb.positions[min(k, bomb.life)] == (r, c):
                return i
        return -1

    def standing_on_bomb(self):
        return self._occupying_bomb(self.pos[0], self.pos[1], 0) != -1

    def _terrain_blocked(self, r, c, k):
        val = int(self.board[r, c])
        if val == Item.Rigid.value:
            return True
        if val == Item.Wood.value:
            opened = int(self.destroyed_at[r, c])
            return opened < 0 or k < opened + FLAME_TAIL + 1
        return False

    def _step_ok(self, r, c, k, nr, nc, stand, action):
        if not self._in_bounds(nr, nc):
            return False
        k2 = k + 1
        if self.lethal(nr, nc, k2):
            return False
        if self._terrain_blocked(nr, nc, k2):
            return False
        if self.enemy is not None and (nr, nc) == self.enemy and (nr, nc) != (r, c):
            return False
        idx = self._occupying_bomb(nr, nc, k2)
        if idx != -1 and not (idx == stand and (nr, nc) == (r, c)):
            return False
        return True

    def _navigation(self, safe_only):
        if safe_only:
            if self._safe_graph is None:
                self._safe_graph = self._build_navigation(True)
            return self._safe_graph
        if self._graph is None:
            self._graph = self._build_navigation(False)
        return self._graph

    def _build_navigation(self, safe_only):
        r0, c0 = self.pos
        stand = self._occupying_bomb(r0, c0, 0)
        start = (r0, c0, 0, stand)
        queue = deque([start])
        seen = {start}
        first = {start: None}
        children = {start: []}
        order = []
        while queue:
            state = queue.popleft()
            order.append(state)
            r, c, k, stand = state
            if k >= HORIZON:
                continue
            for action in MOVE_ACTIONS:
                nr, nc = next_pos(r, c, action)
                if not self._step_ok(r, c, k, nr, nc, stand, action):
                    continue
                # Farming refuses a cell that a blast will reach later.
                # Escape search still crosses those cells to get out.
                if safe_only and not self.can_wait(nr, nc, k + 1):
                    continue
                if action == Action.Stop.value and (nr, nc) == (r, c):
                    nstand = stand
                else:
                    nstand = -1
                nxt = (nr, nc, k + 1, nstand)
                children[state].append(nxt)
                if nxt in seen:
                    continue
                seen.add(nxt)
                first[nxt] = action if k == 0 else first[state]
                children[nxt] = []
                queue.append(nxt)

        shelter = set()
        for state in reversed(order):
            r, c, k, _stand = state
            if self.can_wait(r, c, k) or any(child in shelter for child in children[state]):
                shelter.add(state)

        best = {}
        shelters = {}
        for state in order:
            if state not in shelter:
                continue
            r, c, k, _stand = state
            cell = (r, c)
            action = None if k == 0 else first[state]
            prev = best.get(cell)
            if prev is None or k < prev[0]:
                best[cell] = (k, action)
            # Arrival time at a cell we can actually wait on. An unsafe cell
            # one step away is also in `best` (it leads to safety later) and
            # must not be treated as the escape target.
            if self.can_wait(r, c, k):
                prev_safe = shelters.get(cell)
                if prev_safe is None or k < prev_safe[0]:
                    shelters[cell] = (k, action)
        if not safe_only:
            self._shelters = shelters
        return best

    def action_toward(self, cell):
        """First step of a safe path to cell, or None. Stop (0) is a real action."""
        info = self._navigation(True).get(cell)
        if info is None or info[0] == 0:
            return None
        return info[1]

    def distance_to(self, cell):
        info = self._navigation(True).get(cell)
        if info is None:
            return None
        return info[0]

    def reachable_cells(self):
        return self._navigation(True)

    def dodge(self, avoid=()):
        """Step to the neighbor that stays non-lethal the longest.

        Used when the planned escape move is blocked and standing still dies.
        """
        r, c = self.pos
        stand = self._occupying_bomb(r, c, 0)
        stay = 0
        for t in range(1, HORIZON + 1):
            if self.lethal(r, c, t):
                break
            stay += 1
        best = None
        for action in MOVE_ACTIONS:
            if action in avoid or action == Action.Stop.value:
                continue
            nr, nc = next_pos(r, c, action)
            if not self._step_ok(r, c, 0, nr, nc, stand, action):
                continue
            if self.can_wait(nr, nc, 1):
                return action
            free = 0
            for t in range(1, HORIZON + 1):
                if self.lethal(nr, nc, t):
                    break
                free += 1
            # Stepping into a cell that dies no later than we do is not a dodge.
            if free <= stay:
                continue
            if best is None or free > best[0]:
                best = (free, action)
        if best is None:
            return None
        return best[1]

    def other_step(self, avoid):
        """A legal step that is not in avoid. Used when a move failed to stick."""
        r, c = self.pos
        stand = self._occupying_bomb(r, c, 0)
        moves = []
        for action in MOVE_ACTIONS:
            if action in avoid or action == Action.Stop.value:
                continue
            nr, nc = next_pos(r, c, action)
            if not self._step_ok(r, c, 0, nr, nc, stand, action):
                continue
            val = int(self.board[nr, nc])
            if val in (Item.Rigid.value, Item.Wood.value):
                continue
            if self.bomb_blast[nr, nc] > 0:
                continue
            # A failed step must not be replaced by a cell a blast will reach.
            if not self.can_wait(nr, nc, 1):
                continue
            moves.append(action)
        if moves:
            return moves[0]
        return Action.Stop.value

    def openness(self, r, c):
        """Walkable neighbors. A corner has one; a dead-end bomb has no way back."""
        count = 0
        for action in DELTAS:
            nr, nc = next_pos(r, c, action)
            if not self._in_bounds(nr, nc):
                continue
            val = int(self.board[nr, nc])
            if val == Item.Rigid.value or val == Item.Wood.value:
                continue
            count += 1
        return count

    def escape_action(self, avoid=()):
        """First step onto a path that reaches a cell we can wait on.

        `avoid` holds moves to skip when another shelter is just as close,
        so a blast does not bounce us back and forth.
        """
        if self.can_wait(self.pos[0], self.pos[1], 0):
            return None
        self._navigation(False)
        ranked = []
        for cell, (k, action) in self._shelters.items():
            if k <= 0 or action is None:
                continue
            if self.enemy is None:
                away = 0
            else:
                away = abs(cell[0] - self.enemy[0]) + abs(cell[1] - self.enemy[1])
            # Same travel time: take the shelter farther from the opponent.
            ranked.append((k, -away, action in avoid, action))
        if not ranked:
            return None
        ranked.sort()
        # Waiting on the bomb is not an escape. A move that arrives a step
        # later still gets off the blast; Stop does not.
        for _k, _away, _avoided, action in ranked:
            if action != Action.Stop.value:
                return action
        return None

    def enemy_zone(self):
        """Cells the opponent can occupy after this simultaneous turn."""
        if self.enemy is None:
            return set()
        zone = {self.enemy}
        for action in DELTAS:
            nr, nc = next_pos(self.enemy[0], self.enemy[1], action)
            if not self._in_bounds(nr, nc):
                continue
            val = int(self.board[nr, nc])
            if val == Item.Rigid.value or val == Item.Wood.value:
                continue
            zone.add((nr, nc))
        return zone

    def bomb_is_safe(self):
        """True when a bomb placed under us still has an exit the opponent cannot take."""
        if self.ammo < 1 or self.standing_on_bomb():
            return False
        shadow = World(self.obs, extra_bomb=(self.pos, self.blast_strength))
        # A threatened exit is acceptable when staying put is already lethal.
        # Otherwise wait for a route the opponent cannot step into.
        allow_bad = not self.can_wait(self.pos[0], self.pos[1], 0)
        return shadow._escape_from_placed_bomb(self.enemy_zone(), allow_bad)

    def _escape_from_placed_bomb(self, zone, allow_bad):
        if not self.bombs:
            return False
        bomb_index = len(self.bombs) - 1
        bomb_pos = self.bombs[bomb_index].positions[0]
        if bomb_pos != self.pos:
            return False
        start = (self.pos[0], self.pos[1], 0, bomb_index, False)
        queue = deque([start])
        seen = {start}
        found_bad = False
        # Strength 2 covers every orthogonal neighbor, so the real dodge is
        # two steps: off the bomb, then sideways out of the cross. A longer
        # tunnel is where the opponent steps into the only exit.
        max_escape = 2
        while queue:
            r, c, k, stand, bad_exit = queue.popleft()
            if k > max_escape:
                continue
            if self.can_wait(r, c, k) and (r, c) != bomb_pos:
                # The opponent moves on the same ticks. A shelter they can
                # reach in k steps is a cell they can stand on when we arrive.
                crowded = False
                if self.enemy is not None:
                    crowded = abs(r - self.enemy[0]) + abs(c - self.enemy[1]) <= k
                if not bad_exit and not crowded:
                    return True
                found_bad = True
                continue
            if k >= HORIZON:
                continue
            for action in MOVE_ACTIONS:
                # Leave on the first step. A plan that waits is still on the
                # bomb while the opponent moves onto the exit.
                if k == 0 and action == Action.Stop.value:
                    continue
                nr, nc = next_pos(r, c, action)
                if not self._step_ok(r, c, k, nr, nc, stand, action):
                    continue
                leaving = (r, c) == bomb_pos and (nr, nc) != bomb_pos
                if action == Action.Stop.value and (nr, nc) == (r, c):
                    nstand = stand
                    nbad = bad_exit
                else:
                    nstand = -1
                    nbad = ((nr, nc) in zone) if leaving else bad_exit
                nxt = (nr, nc, k + 1, nstand, nbad)
                if nxt in seen:
                    continue
                seen.add(nxt)
                queue.append(nxt)
        return allow_bad and found_bad

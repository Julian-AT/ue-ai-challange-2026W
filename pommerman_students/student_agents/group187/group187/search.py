"""Item paths and wood-opening spots. Movement itself lives in safety.World."""

from pommerman.constants import Action, Item

from .safety import DELTAS, POWERUPS, next_pos, static_blast

# Visible pickups, best first. Range and ammo make later bombs reveal more items.
PICKUP_PRIORITY = {
    Item.IncrRange.value: 0,
    Item.ExtraBomb.value: 1,
    Item.Kick.value: 2,
}
# Bomb the opponent once this many power-ups are banked, or this late in the game.
KILL_ITEMS = 10
LATE_STEP = 500
# A one-step threat is worth answering a bit earlier, so we are not a free kill.
DEFEND_ITEMS = 6

_OPEN = set(POWERUPS) | {
    Item.Passage.value,
    Item.Flames.value,
    Item.Bomb.value,
    Item.Agent0.value,
    Item.Agent1.value,
    Item.Agent2.value,
    Item.Agent3.value,
}
_STAND = _OPEN - {Item.Flames.value, Item.Bomb.value}


def _borders_open(board, r, c):
    n = len(board)
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        rr, cc = r + dr, c + dc
        if 0 <= rr < n and 0 <= cc < n and int(board[rr, cc]) in _OPEN:
            return True
    return False


def _blast_score(world, cell, items_collected, step):
    """Higher is better. Negative means do not bomb here."""
    cells = static_blast(world.board, cell, world.blast_strength)
    score = 0
    hits_enemy = False
    for rr, cc in cells:
        val = int(world.board[rr, cc])
        if val in POWERUPS:
            return -1
        if val == Item.Wood.value:
            score += 3
            if _borders_open(world.board, rr, cc):
                score += 2
        if world.enemy is not None and (rr, cc) == world.enemy:
            hits_enemy = True
    farmed = items_collected >= KILL_ITEMS or step >= LATE_STEP
    if world.enemy is not None and not farmed:
        er, ec = world.enemy
        # Skip the cell we are standing on. A neighbor of that cell which is
        # also next to the opponent is a bomb that would end the game early.
        for rr, cc in cells:
            if (rr, cc) == cell:
                continue
            if abs(rr - er) + abs(cc - ec) <= 1:
                return -1
    if hits_enemy and farmed:
        score += 8
    return score


def pickup_action(world):
    """Shortest safe path to a visible power-up. Range beats ammo beats kick."""
    best = None
    best_key = None
    for r, c, value in world.powerups:
        dist = world.distance_to((r, c))
        if dist is None or dist == 0:
            continue
        key = (dist, PICKUP_PRIORITY.get(value, 9))
        if best_key is None or key < best_key:
            best_key = key
            best = (r, c)
    if best is None:
        return None
    return world.action_toward(best)


def farm_action(world, items_collected, step):
    """Bomb a good spot under us, otherwise walk to a nearby one.

    A distant spot has to be clearly better before it is worth the trip.
    Walking across the board while a wooden wall is already in range is how
    item collection falls behind.
    """
    if world.ammo < 1 or world.standing_on_bomb():
        return None

    spots = []
    for cell, (dist, _action) in world.reachable_cells().items():
        if int(world.board[cell]) not in _STAND:
            continue
        if world.bomb_blast[cell] > 0:
            continue
        score = _blast_score(world, cell, items_collected, step)
        if score <= 0:
            continue
        spots.append((dist, score, cell))
    if not spots:
        return None

    here = next((spot for spot in spots if spot[2] == world.pos), None)
    if here is not None:
        better_nearby = [
            spot for spot in spots
            if 0 < spot[0] <= 2 and spot[1] > here[1]
        ]
        if not better_nearby and world.bomb_is_safe():
            return Action.Bomb.value

    nearest = min(spot[0] for spot in spots)
    close = [spot for spot in spots if spot[0] <= nearest + 3]
    close.sort(key=lambda spot: (-spot[1], spot[0]))
    for dist, _score, cell in close:
        if cell == world.pos:
            if world.bomb_is_safe():
                return Action.Bomb.value
            continue
        action = world.action_toward(cell)
        if action is not None:
            return action
    return None


def attack_action(world, items_collected, step):
    """Bomb an opponent who is already in range, once farming has paid off."""
    if world.ammo < 1 or world.standing_on_bomb() or world.enemy is None:
        return None
    blast = static_blast(world.board, world.pos, world.blast_strength)
    if world.enemy not in blast:
        return None
    distance = abs(world.pos[0] - world.enemy[0]) + abs(world.pos[1] - world.enemy[1])
    farmed = items_collected >= KILL_ITEMS or step >= LATE_STEP
    threatened = distance <= 1 and items_collected >= DEFEND_ITEMS
    if not (farmed or threatened):
        return None
    if world.bomb_is_safe():
        return Action.Bomb.value
    return None


def is_trap_step(world, action):
    """True when this move walks into a one-exit cell the opponent can close.

    Leaving a cell that is already a dead-end is not a trap. A power-up on the
    cell is collected and we step back out on the next turn.
    """
    if action not in DELTAS:
        return False
    if world.openness(world.pos[0], world.pos[1]) <= 1:
        return False
    nr, nc = next_pos(world.pos[0], world.pos[1], action)
    if not world._in_bounds(nr, nc):
        return False
    if world.openness(nr, nc) > 1:
        return False
    if int(world.board[nr, nc]) in POWERUPS:
        return False
    if world.enemy is None:
        return False
    return abs(nr - world.enemy[0]) + abs(nc - world.enemy[1]) <= 4


def reposition_action(world):
    """Step out of a corner, or away from an opponent who is already close.

    Used when no wood or pickup is reachable, which is when sitting still
    lets the opponent walk up and bomb the only exit.
    """
    r, c = world.pos
    here = world.openness(r, c)
    enemy = world.enemy
    if enemy is None:
        enemy_dist = None
    else:
        enemy_dist = abs(r - enemy[0]) + abs(c - enemy[1])
    best = None
    best_key = None
    for action in DELTAS:
        nr, nc = next_pos(r, c, action)
        if world.distance_to((nr, nc)) != 1:
            continue
        opened = world.openness(nr, nc)
        if enemy is None:
            away = 0
        else:
            away = abs(nr - enemy[0]) + abs(nc - enemy[1]) - enemy_dist
        key = (opened, away)
        if best_key is None or key > best_key:
            best_key = key
            best = action
    if best is None:
        return None
    if here <= 1:
        return best
    if enemy_dist is not None and enemy_dist <= 3 and best_key[1] > 0:
        return best
    return None


def wander_action(world):
    """Step toward the nearest cell beside a wooden wall."""
    woods = (world.board == Item.Wood.value).nonzero()
    best = None
    best_dist = None
    for r, c in zip(woods[0], woods[1]):
        r = int(r)
        c = int(c)
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < world.n and 0 <= nc < world.n):
                continue
            dist = world.distance_to((nr, nc))
            if dist is None or dist == 0:
                continue
            if best_dist is None or dist < best_dist:
                best_dist = dist
                best = (nr, nc)
    if best is None:
        return None
    return world.action_toward(best)

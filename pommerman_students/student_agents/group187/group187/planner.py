"""Goals (items, wood to bomb, reveals) and their time-aware pull.

Boards are flat 121-cell lists, index r * 11 + c.
"""

from . import bits
from .bits import nb
from .params import Params
from .timeline import Timeline

RIGID, WOOD = 1, 2
EXTRA_BOMB, INCR_RANGE, KICK = 6, 7, 8
FLOOD_STEPS = 30
_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def item_value(kind: int, ammo: int, strength: int, can_kick: bool, p: Params) -> float:
    """Every item counts for the tiebreak; useful ones count more."""
    bonus = 0.0
    if kind == KICK and not can_kick:
        bonus = p.kick_bonus
    elif kind == EXTRA_BOMB:
        bonus = p.ammo_bonus / max(1, ammo - 1)
    elif kind == INCR_RANGE:
        bonus = p.range_bonus / max(1, strength - 2)
    return p.item_value + bonus


def blast_cells(board: list[int], pos: tuple[int, int], strength: int) -> list[tuple[int, int]]:
    """Cells a bomb at pos would cover; stops at rigid, includes and stops at wood."""
    out = [pos]
    for dr, dc in _DIRS:
        r, c = pos
        for _ in range(strength - 1):
            r, c = r + dr, c + dc
            if not (0 <= r < 11 and 0 <= c < 11) or board[r * 11 + c] == RIGID:
                break
            out.append((r, c))
            if board[r * 11 + c] == WOOD:
                break
    return out


def bomb_spot_value(
    board: list[int],
    pos: tuple[int, int],
    strength: int,
    doomed_wood: int,
    p_item: float,
    p: Params,
) -> float:
    """Expected item value freed by a bomb here, minus visible items it burns."""
    value = 0.0
    for r, c in blast_cells(board, pos, strength):
        cell = board[r * 11 + c]
        if cell == WOOD and not doomed_wood & bits.BIT[r][c]:
            value += p_item * p.item_value
        elif EXTRA_BOMB <= cell <= KICK:
            value -= p.burn_item_penalty
    return value


def goals(
    board: list[int],
    tl: Timeline,
    ammo: int,
    strength: int,
    can_kick: bool,
    p_item: float,
    wood_ever: int,
    p: Params,
) -> dict[int, float]:
    """Goal bit -> value. `wood_ever` marks cells that were wood at some point."""
    out: dict[int, float] = {}
    for r, c in bits.cells(tl.powerups[0]):
        out[bits.BIT[r][c]] = item_value(board[r * 11 + c], ammo, strength, can_kick, p)
    reveal = p_item * p.item_value
    doomed = tl.wood[0] & ~tl.wood[-1]
    for r, c in bits.cells(doomed | (tl.lethal[0] & wood_ever)):
        b = bits.BIT[r][c]
        out[b] = max(out.get(b, 0.0), reveal)
    if ammo == 0 and not out:
        return out
    discount = p.bomb_spot_discount * (1.0 if ammo > 0 else 0.5)
    open_cells = ~tl.blocked[0] & bits.INSIDE
    for r, c in bits.cells(open_cells & ~tl.lethal[0]):
        v = bomb_spot_value(board, (r, c), strength, doomed, p_item, p) * discount
        if v > 0:
            b = bits.BIT[r][c]
            out[b] = max(out.get(b, 0.0), v)
    return out


def pull(tl: Timeline, start: int, targets: dict[int, float], gamma: float) -> float:
    """Best discounted goal value reachable from start, honouring the timeline.

    A visible item only counts if it still exists when we arrive.
    """
    if not targets:
        return 0.0
    want = 0
    for b in targets:
        want |= b
    best = 0.0
    reach = start
    seen = 0
    h = tl.horizon
    for t in range(FLOOD_STEPS + 1):
        if t:
            i = min(t, h)
            lethal = tl.lethal[i] if t <= h else 0
            grown = ((nb(reach) & ~tl.blocked[i]) | reach) & ~lethal
            if grown == reach and t > h:
                break
            reach = grown
        hit = reach & want & ~seen & (tl.powerups[min(t, h)] | ~tl.powerups[0])
        if hit:
            seen |= hit
            factor = gamma**t
            while hit:
                low = hit & -hit
                best = max(best, targets[low] * factor)
                hit ^= low
    return best

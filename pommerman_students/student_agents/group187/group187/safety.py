"""Survivability: how much room an agent keeps to outlive every known bomb.

Forward pass: cells reachable at each step t (waiting allowed) that are not
lethal at t, not blocked, and not possibly occupied by the other agent,
whose body spreads for `k` steps and then stays. Backward pass keeps only
cells from which the horizon can still be reached. The score sums the
surviving (cell, t) pairs; 0 means no escape under these assumptions.
"""

from .bits import nb
from .timeline import Timeline


def spread(tl: Timeline, start: int, k: int) -> list[int]:
    """Cells the agent at `start` may occupy at each t (0 if it has none)."""
    out = [start]
    s = start
    for t in range(1, tl.horizon + 1):
        if s and t <= k:
            s = ((nb(s) & ~tl.blocked[t]) | s) & ~tl.lethal[t]
        else:
            s &= ~tl.lethal[t]
        out.append(s)
    return out


def survivability(tl: Timeline, me: int, other: int, k: int) -> int:
    blockers = spread(tl, other, k) if other else None
    layers = [me]
    r = me
    for t in range(1, tl.horizon + 1):
        enter = nb(r) & ~tl.blocked[t]
        if blockers is not None:
            enter &= ~blockers[t]
        r = (enter | r) & ~tl.lethal[t]
        if not r:
            return 0
        layers.append(r)
    alive = r
    total = alive.bit_count()
    for t in range(tl.horizon - 1, -1, -1):
        alive = layers[t] & (alive | nb(alive))
        total += alive.bit_count()
    return total


def territory(free: int, me: int, other: int) -> tuple[int, int]:
    """Cells each agent reaches strictly first, walking only on `free` cells.

    Fronts grow one step at a time; a cell both reach on the same step
    belongs to neither.
    """
    mine, theirs = me, other
    seen = me | other
    while True:
        grow_me = nb(mine) & free & ~seen
        grow_them = nb(theirs) & free & ~seen
        if not grow_me and not grow_them:
            return mine, theirs
        both = grow_me & grow_them
        mine |= grow_me & ~both
        theirs |= grow_them & ~both
        seen |= grow_me | grow_them

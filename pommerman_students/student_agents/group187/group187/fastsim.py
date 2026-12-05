"""Exact port of ForwardModel.step on plain Python objects.

Same phases and the same order-dependent collision and kick resolution as
the engine, on a flat 121-cell list board with integer actions and
directions. Hidden items are not modelled (wood burns to passage). Tests
compare it with the engine transition by transition.
"""

from collections import defaultdict

N = 11
PASSAGE, RIGID, WOOD, BOMB, FLAMES = 0, 1, 2, 3, 4
EXTRA_BOMB, INCR_RANGE, KICK = 6, 7, 8
STOP, UP, DOWN, LEFT, RIGHT, LAY = range(6)
BOMB_LIFE = 10
FLAME_LIFE = 2
MAX_AMMO = 10
MAX_STRENGTH = 10
DELTA = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))

Pos = tuple[int, int]


class Agent:
    __slots__ = ("alive", "ammo", "id", "kick", "pos", "strength")

    def __init__(
        self, agent_id: int, pos: Pos, ammo: int, strength: int, kick: bool, alive: bool
    ) -> None:
        self.id = agent_id
        self.pos = pos
        self.ammo = ammo
        self.strength = strength
        self.kick = kick
        self.alive = alive

    def copy(self) -> "Agent":
        return Agent(self.id, self.pos, self.ammo, self.strength, self.kick, self.alive)


class Bomb:
    __slots__ = ("direction", "life", "owner", "pos", "strength")

    def __init__(self, owner: Agent, pos: Pos, life: int, strength: int, direction: int) -> None:
        self.owner = owner
        self.pos = pos
        self.life = life
        self.strength = strength
        self.direction = direction


class Flame:
    __slots__ = ("life", "pos")

    def __init__(self, pos: Pos, life: int) -> None:
        self.pos = pos
        self.life = life


class State:
    __slots__ = ("agents", "board", "bombs", "flames")

    def __init__(
        self, board: list[int], agents: list[Agent], bombs: list[Bomb], flames: list[Flame]
    ) -> None:
        self.board = board
        self.agents = agents
        self.bombs = bombs
        self.flames = flames

    def copy(self) -> "State":
        agents = [a.copy() for a in self.agents]
        bombs = [
            Bomb(agents[b.owner.id], b.pos, b.life, b.strength, b.direction) for b in self.bombs
        ]
        flames = [Flame(f.pos, f.life) for f in self.flames]
        return State(self.board[:], agents, bombs, flames)


def _next(pos: Pos, direction: int) -> Pos:
    dr, dc = DELTA[direction]
    return (pos[0] + dr, pos[1] + dc)


def _on_board(pos: Pos) -> bool:
    return 0 <= pos[0] < N and 0 <= pos[1] < N


def _crossing(current: Pos, desired: Pos) -> tuple[str, int, int]:
    if current[0] != desired[0]:
        return ("X", min(current[0], desired[0]), current[1])
    return ("Y", current[0], min(current[1], desired[1]))


def step(s: State, actions: list[int]) -> State:
    """Advance a copy of `s` by one joint action, exactly like the engine."""
    s = s.copy()
    board = s.board

    flames = []
    for f in s.flames:
        r, c = f.pos
        if f.life == 0:
            board[r * N + c] = PASSAGE
        else:
            f.life -= 1
            flames.append(f)
    for f in flames:
        board[f.pos[0] * N + f.pos[1]] = FLAMES

    bombs = s.bombs
    alive = [a for a in s.agents if a.alive]
    desired_agent = [a.pos for a in alive]
    for i, a in enumerate(alive):
        r, c = a.pos
        board[r * N + c] = PASSAGE
        action = actions[a.id]
        if action == STOP:
            continue
        if action == LAY:
            if not any(b.pos == a.pos for b in bombs) and a.ammo > 0:
                a.ammo -= 1
                bombs.append(Bomb(a, a.pos, BOMB_LIFE, a.strength, 0))
            continue
        nr, nc = _next(a.pos, action)
        if 0 <= nr < N and 0 <= nc < N and board[nr * N + nc] not in (RIGID, WOOD):
            desired_agent[i] = (nr, nc)

    desired_bomb = [b.pos for b in bombs]
    for j, b in enumerate(bombs):
        r, c = b.pos
        board[r * N + c] = PASSAGE
        if b.direction:
            nr, nc = _next(b.pos, b.direction)
            if 0 <= nr < N and 0 <= nc < N:
                cell = board[nr * N + nc]
                if cell not in (EXTRA_BOMB, INCR_RANGE, KICK, RIGID, WOOD):
                    desired_bomb[j] = (nr, nc)

    crossings: dict[tuple[str, int, int], tuple[int, bool]] = {}
    for i, a in enumerate(alive):
        if desired_agent[i] != a.pos:
            border = _crossing(a.pos, desired_agent[i])
            if border in crossings:
                desired_agent[i] = a.pos
                other, _ = crossings[border]
                desired_agent[other] = alive[other].pos
            else:
                crossings[border] = (i, True)
    for j, b in enumerate(bombs):
        if desired_bomb[j] != b.pos:
            border = _crossing(b.pos, desired_bomb[j])
            if border in crossings:
                desired_bomb[j] = b.pos
                other, is_agent = crossings[border]
                if not is_agent:
                    desired_bomb[other] = bombs[other].pos
            else:
                crossings[border] = (j, False)

    agent_occ: defaultdict[Pos, int] = defaultdict(int)
    bomb_occ: defaultdict[Pos, int] = defaultdict(int)
    for p in desired_agent:
        agent_occ[p] += 1
    for p in desired_bomb:
        bomb_occ[p] += 1

    change = True
    while change:
        change = False
        for i, a in enumerate(alive):
            d = desired_agent[i]
            if d != a.pos and (agent_occ[d] > 1 or bomb_occ[d] > 1):
                desired_agent[i] = a.pos
                agent_occ[a.pos] += 1
                change = True
        for j, b in enumerate(bombs):
            d = desired_bomb[j]
            if d != b.pos and (bomb_occ[d] > 1 or agent_occ[d] > 1):
                desired_bomb[j] = b.pos
                bomb_occ[b.pos] += 1
                change = True

    agent_by_kicked: dict[int, int] = {}
    kicked_by_agent: dict[int, int] = {}
    delayed_bombs: list[tuple[int, Pos]] = []
    delayed_agents: list[tuple[int, Pos]] = []
    for j, b in enumerate(bombs):
        d = desired_bomb[j]
        if agent_occ[d] == 0:
            continue
        movers = [i for i in range(len(alive)) if desired_agent[i] == d]
        if not movers:
            continue
        i = movers[0]
        a = alive[i]
        if d == a.pos:
            if d != b.pos:
                delayed_bombs.append((j, b.pos))
            continue
        if not a.kick:
            delayed_bombs.append((j, b.pos))
            delayed_agents.append((i, a.pos))
            continue
        direction = actions[a.id]
        target = _next(d, direction)
        if (
            _on_board(target)
            and agent_occ[target] == 0
            and bomb_occ[target] == 0
            and board[target[0] * N + target[1]] not in (EXTRA_BOMB, INCR_RANGE, KICK, RIGID, WOOD)
        ):
            bomb_occ[d] = 0
            delayed_bombs.append((j, target))
            agent_by_kicked[j] = i
            kicked_by_agent[i] = j
            b.direction = direction
        else:
            delayed_bombs.append((j, b.pos))
            delayed_agents.append((i, a.pos))

    for j, p in delayed_bombs:
        desired_bomb[j] = p
        bomb_occ[p] += 1
        change = True
    for i, p in delayed_agents:
        desired_agent[i] = p
        agent_occ[p] += 1
        change = True

    while change:
        change = False
        for i, a in enumerate(alive):
            d = desired_agent[i]
            if d != a.pos and (agent_occ[d] > 1 or bomb_occ[d] != 0):
                if i in kicked_by_agent:
                    j = kicked_by_agent[i]
                    desired_bomb[j] = bombs[j].pos
                    bomb_occ[bombs[j].pos] += 1
                    del agent_by_kicked[j]
                    del kicked_by_agent[i]
                desired_agent[i] = a.pos
                agent_occ[a.pos] += 1
                change = True
        for j, b in enumerate(bombs):
            d = desired_bomb[j]
            if d == b.pos and j not in agent_by_kicked:
                continue
            if bomb_occ[d] > 1 or agent_occ[d] != 0:
                desired_bomb[j] = b.pos
                bomb_occ[b.pos] += 1
                i = agent_by_kicked.get(j)
                if i is not None:
                    desired_agent[i] = alive[i].pos
                    agent_occ[alive[i].pos] += 1
                    del kicked_by_agent[i]
                    del agent_by_kicked[j]
                change = True

    for j, b in enumerate(bombs):
        if desired_bomb[j] == b.pos and j not in agent_by_kicked:
            b.direction = 0
        else:
            b.pos = desired_bomb[j]

    for i, a in enumerate(alive):
        if desired_agent[i] != a.pos:
            a.pos = _next(a.pos, actions[a.id])
            cell = board[a.pos[0] * N + a.pos[1]]
            if cell == EXTRA_BOMB:
                a.ammo = min(a.ammo + 1, MAX_AMMO)
            elif cell == INCR_RANGE:
                a.strength = min(a.strength + 1, MAX_STRENGTH)
            elif cell == KICK:
                a.kick = True

    exploded = [False] * (N * N)
    fresh = False
    for b in bombs:
        b.life -= 1
        if b.life == 0:
            fresh = True
        elif board[b.pos[0] * N + b.pos[1]] == FLAMES:
            b.life = 0
            fresh = True
    while fresh:
        remaining = []
        fresh = False
        for b in bombs:
            if b.life != 0:
                remaining.append(b)
                continue
            b.owner.ammo = min(b.owner.ammo + 1, MAX_AMMO)
            _blast(board, b, exploded)
        bombs = remaining
        for b in bombs:
            if exploded[b.pos[0] * N + b.pos[1]]:
                b.life = 0
                fresh = True

    for b in bombs:
        board[b.pos[0] * N + b.pos[1]] = BOMB
    for k in range(N * N):
        if exploded[k]:
            flames.append(Flame((k // N, k % N), FLAME_LIFE))
    for f in flames:
        board[f.pos[0] * N + f.pos[1]] = FLAMES
    for a in alive:
        k = a.pos[0] * N + a.pos[1]
        if board[k] == FLAMES:
            a.alive = False
        else:
            board[k] = 10 + a.id
    s.bombs = bombs
    s.flames = flames
    return s


def _blast(board: list[int], b: Bomb, exploded: list[bool]) -> None:
    r, c = b.pos
    rays = (
        ((r - i, c) for i in range(1, b.strength)),
        ((r + i, c) for i in range(b.strength)),
        ((r, c - i) for i in range(1, b.strength)),
        ((r, c + i) for i in range(1, b.strength)),
    )
    for ray in rays:
        for rr, cc in ray:
            if not (0 <= rr < N and 0 <= cc < N):
                break
            k = rr * N + cc
            if board[k] == RIGID:
                break
            exploded[k] = True
            if board[k] == WOOD:
                break

"""Game memory across turns: opponent stats, bomb owners, item belief.

Opponent ammo, blast strength and kick are not observable. They are inferred
from visible pickups, the strength of bombs the opponent lays, kicks, and
the number of its bombs alive at once. `*_hi` are upper bounds that also
absorb pickups we could not see (an item revealed and taken in one step).
"""

from dataclasses import dataclass, field

import numpy as np

from . import bits
from .obs import BombObs, Pos, View

EXTRA_BOMB, INCR_RANGE, KICK = 6, 7, 8
WOOD, FLAMES = 2, 4
TOTAL_ITEMS = 20
FRESH_BOMB_LIFE = 9
MAX_STRENGTH = 10
MAX_AMMO = 10
ME, OPP, UNKNOWN = 0, 1, -1


@dataclass
class OppStats:
    strength: int = 2
    strength_hi: int = 2
    ammo: int = 1
    ammo_hi: int = 1
    kick: bool = False
    kick_hi: bool = False
    unseen: int = 0
    unseen_since_bomb: int = 0


@dataclass
class Tracker:
    step: int = 0
    prev: View | None = None
    opp: OppStats = field(default_factory=OppStats)
    owners: dict[Pos, int] = field(default_factory=dict)
    wood_ever: np.ndarray = field(default_factory=lambda: np.zeros((11, 11), dtype=bool))
    revealed: set[Pos] = field(default_factory=set)
    history: list[Pos] = field(default_factory=list)

    def update(self, view: View) -> None:
        self.wood_ever |= view.board == WOOD
        prev = self.prev
        if prev is not None:
            self._track_owners(prev, view)
            self._track_opponent(prev, view)
            self._track_reveals(view)
        else:
            self.owners = {b.pos: self._new_owner(b, view) for b in view.bombs}
        self.prev = view
        self.history.append(view.pos)
        self.step += 1

    def wood_ever_bits(self) -> int:
        return bits.from_bool(self.wood_ever)

    def owner(self, pos: Pos) -> int:
        return self.owners.get(pos, UNKNOWN)

    def opp_estimate(self, board: np.ndarray, mode: str = "expected") -> tuple[int, int, bool]:
        """Expected (strength, ammo capacity, kick) for simulated opponent bombs.

        Each unseen pickup held an item with probability p_item, a third of
        them of each kind. Bombs the opponent has laid are always observed
        exactly, so this only shapes hypothetical bombs in the search.
        `mode` "observed" ignores unseen pickups and "max" assumes every one
        held the worst item; both exist for ablation experiments.
        """
        o = self.opp
        if mode == "observed":
            return o.strength, o.ammo, o.kick
        if mode == "max":
            return o.strength_hi, o.ammo_hi, o.kick_hi
        per_kind = self.p_item(board) / 3
        strength = min(o.strength_hi, o.strength + round(o.unseen_since_bomb * per_kind))
        ammo = min(o.ammo_hi, o.ammo + round(o.unseen * per_kind))
        kick = o.kick or 1 - (1 - per_kind) ** o.unseen > 0.5
        return strength, ammo, kick

    def opp_bombs_alive(self) -> int:
        return sum(1 for o in self.owners.values() if o == OPP)

    def p_item(self, board: np.ndarray) -> float:
        """Chance that a given unburnt wood cell hides an item."""
        burning = int(np.count_nonzero((board == FLAMES) & self.wood_ever))
        wood = int(np.count_nonzero(board == WOOD)) + burning
        hidden = TOTAL_ITEMS - len(self.revealed)
        return 0.0 if wood == 0 else min(1.0, max(0.0, hidden / wood))

    @staticmethod
    def _new_owner(bomb: BombObs, view: View) -> int:
        if bomb.life != FRESH_BOMB_LIFE:
            return UNKNOWN
        if bomb.pos == view.pos:
            return ME
        if bomb.pos == view.opp_pos:
            return OPP
        return UNKNOWN

    def _track_owners(self, prev: View, view: View) -> None:
        before = {b.pos: b for b in prev.bombs}
        owners: dict[Pos, int] = {}
        for b in view.bombs:
            source = before.get(b.pos)
            if b.direction:
                dr, dc = _DELTA[b.direction]
                moved_from = before.get((b.pos[0] - dr, b.pos[1] - dc))
                if moved_from is not None and moved_from.life == b.life + 1:
                    source = moved_from
            if source is not None and source.life == b.life + 1:
                owners[b.pos] = self.owners.get(source.pos, UNKNOWN)
            else:
                owners[b.pos] = self._new_owner(b, view)
                if owners[b.pos] == OPP:
                    self.opp.strength = self.opp.strength_hi = b.strength
                    self.opp.unseen_since_bomb = 0
        self.owners = owners
        alive = self.opp_bombs_alive()
        self.opp.ammo = max(self.opp.ammo, alive)
        self.opp.ammo_hi = max(self.opp.ammo_hi, alive)

    def _track_opponent(self, prev: View, view: View) -> None:
        now, before = view.opp_pos, prev.opp_pos
        if now is None or before is None or now == before:
            return
        o = self.opp
        cell = int(prev.board[now])
        if cell == EXTRA_BOMB:
            o.ammo = min(o.ammo + 1, MAX_AMMO)
            o.ammo_hi = min(o.ammo_hi + 1, MAX_AMMO)
        elif cell == INCR_RANGE:
            o.strength = min(o.strength + 1, MAX_STRENGTH)
            o.strength_hi = min(o.strength_hi + 1, MAX_STRENGTH)
        elif cell == KICK:
            o.kick = o.kick_hi = True
        elif cell == FLAMES and self.wood_ever[now] and now not in self.revealed:
            o.ammo_hi = min(o.ammo_hi + 1, MAX_AMMO)
            o.strength_hi = min(o.strength_hi + 1, MAX_STRENGTH)
            o.kick_hi = True
            o.unseen += 1
            o.unseen_since_bomb += 1
        if any(b.pos == now for b in prev.bombs):
            o.kick = o.kick_hi = True

    def _track_reveals(self, view: View) -> None:
        powerups = (view.board >= EXTRA_BOMB) & (view.board <= KICK) & self.wood_ever
        for r, c in np.argwhere(powerups):
            self.revealed.add((int(r), int(c)))


_DELTA = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}

# Council round 1: maximum playing strength (Claude, strength lens)

Date: 2026-12-05. Lens: the highest strength ceiling reachable under the
constraints, assuming the best rivals also read the NeurIPS winners.
Short names as in the critic: LOC, GOR, DOCK, ARX, ADJ, LRN, GH, CRIT, CODEX.
`FW/` = `pommerman_students/pommerman/`. Numbers marked EST are my estimates,
not measurements. Nothing here was run; this is a design.

## 0. The proposal in one paragraph

Build **SMS: scenario-evaluated, selectively deepened joint-action max-min**.
A lean bitboard simulator (full rules, verified against `FW/forward_model.py`)
feeds three layers: (1) an Osogami-style *scenario evaluator* that turns any
state into time-indexed survivability counts for both agents, cached by bomb
configuration; (2) the exact 6x6 joint-action matrix at the root, with that
evaluator at every leaf (this alone is "hakozaki in Python"); (3) selective
Görög-style deepening to joint depth 2, and own-move depth 3 for the two best
root moves, using iterative deepening and Sequential Halving, backed up with
`(1 - beta) * min + beta * E_q`, where `q` is an online-fitted opponent model
that never touches the safety decision. Anti-draw comes from territory,
trap pressure and a wood-aware approach term whose weights ramp with the step
count, plus a clipped own-survivability threshold that relaxes late. Offline
compute goes into simulator fuzzing, TreeStrap-style regression of the leaf
weights onto deep-search values, and CMA-ES over about ten search parameters
against a zoo that includes a Python port of Görög's frankfurt. No neural
network at play time unless a stated gate is passed.

## 1. Design

### 1.1 Lean simulator

Representation (follows LOC 5.2, which measured this layout):

- 13x13 padded board, cell index `r*13 + c`, border cells rigid, so the four
  neighbour shifts are `<<1, >>1, <<13, >>13` with no wrap masks. All cell
  sets are Python-int bitboards (169 bits): `RIGID`, `WOOD`, `ITEM_AMMO`,
  `ITEM_RANGE`, `ITEM_KICK`, `FLAME1`, `FLAME2`, `FLAME3` (by observed
  `flame_life`), `BOMBS`.
- Bombs: a tuple of `(cell, life, strength, dir, owner)` tuples; owner 0, 1
  or -1 (unknown). Agents: `(cell, alive, ammo, strength, kick, picked)` for
  both seats. The state is one immutable tuple, so "copy" is free
  (LOC 5.2: bitboard copy 0.04 us).
- Hidden items: the search never knows them. Wood holds nothing in the
  simulator; the evaluator adds the exact posterior value
  `P(item) = (20 - revealed) / wood_left` (LRN 0.3) for wood that burns
  within the horizon.
- Precomputed at construction: `RAY[cell][dir]` cell lists, neighbour masks,
  per-cell popcount tables.

What is simulated: the exact 10-phase order of `ForwardModel.step`
(LOC 1.3; `FW/forward_model.py:133-495`): flame tick and item reveal,
agent intents, bomb intents, crossings, same-target fixed point, kicks
(including kicks failing when the target is contested, LOC 1.4 case 27),
second fixed point, commit and pickups, bomb tick with chains (ray stops
before rigid, includes and stops at wood, passes agents, bombs, items,
flames; reach `strength - 1`, `FW/characters.py:140-148`), flame painting,
death on post-move cell. A fast path skips phases 3 to 7 when no bomb is
moving and neither agent targets a bomb cell or the other agent's cell
(the common case); otherwise the general fixed-point code runs.

Agent-free bomb timeline (the scenario rollout, used by the evaluator):
for a given bomb tuple and wood mask, compute explosion tick per bomb with
chain propagation (fixed point over at most 10 static bombs; moving bombs are
stepped tick by tick), then per tick the lethal mask `L[t]` (flames alive at
end of tick t) and the obstacle mask `O[t]` (wood not yet burned, unexploded
bombs). Horizon T = 12 covers a fresh fuse (9) plus flame life (lethal at
L, L+1, L+2; LOC 1.7). Cached by `(bomb tuple, wood mask)`; within one
root search there are at most four distinct bomb sets per joint ply
(neither, us, them, both bombed), so the cache hit rate is high.

Verification, a blocking gate for everything else:

1. All 36 hand-built cases from LOC 1.4 to 1.8 as unit tests in `tests/`.
2. Differential fuzzing: states recorded from 2,000 zoo games (including a
   random-bomber with kick to generate kicks and moving bombs) plus synthetic
   states (bombs with random directions adjacent to kick-capable agents,
   overlapping flames, chains through just-burned wood, LOC 1.8 case 21).
   For each state all 36 joint actions; compare every field against
   `ForwardModel.step` fed the env's true items. Target: 10^6 transitions
   and 10^4 50-step rollouts, zero mismatches.
3. Timeline check: `L[t]` from the agent-free timeline must equal the flame
   map of `ForwardModel.step` run with both agents removed, for 10^5 states.

Speed target: full-rules step at most 8 us median on the M4 Pro (LOC measured
about 4 us without kicks and guessed +30 to 60 % for full rules), so about
27 us on the i5 at the critic's 3.4x factor (CRIT finding 5). EST.

### 1.2 State tracking

- Own step counter incremented per `act` call; the env lasts 801 steps and
  `obs['step_count']` lags (LOC 1.9, CRIT C1).
- Opponent ammo, strength, kick: start 1/2/False; strength read exactly
  from `bomb_blast_strength` when they lay a bomb (new bomb with life 9 under
  them); ammo from own-bomb count and pickups; kick from a pickup seen or a
  kick observed (Görög OSF 2.1, `osf_gorog2019.txt`; LOC 1.10). Blind pickup
  (LOC 1.8 case 20): if the opponent stepped onto a former-wood flame_life-1
  cell, set `kick_uncertain = True`; the safety filter then assumes kick.
- Bomb owners: bomb first seen with life 9 under an agent belongs to it;
  carried across turns by position and direction.
- Repetition history: hash of (our cell, their cell, bomb tuple) for the
  last 12 real turns.
- `act` accepts a tuple observation (`check_submission.py:45-49`, LOC 1.10)
  and returns a plain `int`.

### 1.3 Scenario evaluator (the core; Osogami/dypm in bitboards)

For a state `s` and agent `i`, with the other agent `j`:

1. Timeline `L[t], O[t]` from the cache.
2. Opponent spreading with pessimism level `k`: `Spread_j[t]` = cells `j`
   can reach within `min(t, k)` steps (bitboard flood through
   `~O & ~L`). These cells are blocked for `i` at tick t (body blocking).
   This is dypm's "limit the opponents' spreading to a pessimism level number
   of steps" (`osogami_1902.10870.txt`, sec. 3, and ARX 5.4).
3. Forward reachability for `i`:
   `R[0] = {cell_i}`,
   `R[t+1] = (R[t] | shifts(R[t])) & ~O[t+1] & ~L[t+1] & ~Spread_j[t+1]`.
4. Backward pruning: `A[T] = R[T]`,
   `A[t] = R[t] & (A[t+1] | shifts_back(A[t+1]))`.
5. `S_i = sum_t popcount(A[t])`, the number of (cell, time) pairs from which
   `i` survives to T (dypm's survivability, ARX 5.4). `S_i = 0` means no
   escape in this scenario.

Cost EST: 12 flood steps plus 12 backward steps, each a handful of int ops:
about 5 to 7 us per agent on the M4 (LOC 5.2 measured 3 us for a 13-tick
escape check), about 20 us on the i5.

Two pessimism levels are parameters: `k_self` (how much we fear their body
blocking when computing our safety, init 3, Osogami's competition value) and
`k_opp` (how much we assume we can block them when computing their
survivability, init 2). Kick escapes for a kick-capable agent are not in the
flood; `S_opp = 0` therefore counts as a kill certificate only if the
opponent cannot kick or no bomb is adjacent to its reachable set. That
condition is checked separately.

### 1.4 Safety filter (root, worst case, never uses the opponent model)

For each own action `a` and every opponent action `b` (all 6, with bomb and
kick, using pessimistic opponent abilities when uncertain), take the exact
successor and compute `S_me` with `k_self`. `a` is SAFE iff `S_me > 0` for
all `b`. Search only considers SAFE actions. Fallbacks, in order:

1. No SAFE action: choose `a` maximising the number of opponent replies `b`
   with `S_me > 0`, weighted by the opponent model (this is the only place
   the model may influence a survival decision, and only when every action is
   already unsafe), tie-break by latest death tick.
2. Death certain under every `a` and `b`: choose `a` minimising the
   opponent's average survivability ("take them with me"); a double death is
   a draw (0 points) instead of giving a rival a point (LOC 1.9, case 19).

This covers Hypersonic's first-move pruning and its two-turn `can_kill`
check (ADJ 1.1) once depth 2 is added, because the opponent's second-ply bomb
is then enumerated.

### 1.5 Search

**Layer A, always runs (about 5 ms on the i5, EST).** Full joint matrix
`M[a][b]` over SAFE `a` and all `b`, leaf value `V` (1.7). This is
hakozaki's decision layer (DOCK 3.3 to 3.5) with a weighted objective
instead of its item-first cascade.

**Interaction test.** "Engaged" iff the wood-aware BFS distance between the
agents (wood costs 3) is at most `R_int` (init 7), or any bomb's blast can
reach either agent within its fuse. Görög branched the enemy when Manhattan
distance < 10 (GOR 1.2); on 11x11 that is almost always true, so I use a
path distance instead.

**Layer B, engaged (joint depth 2).** For root actions in Layer-A order,
expand every joint child `(a, b)` one more joint ply over SAFE-for-us `a2`
and opponent `b2` (prune opponent actions that kill only the opponent; they
can only raise our min). Leaves get `V`. Budget EST: after pruning about
4 own x 6 opp per ply, so 24 x 24 = 576 leaves; at about 80 us per leaf on
the i5 (step 27 + two survivability floods 40 + territory and terms 15) that
is about 46 ms. Full unpruned 36 x 36 = 1296 leaves is about 105 ms. Both fit.

**Layer C, if time remains.** Sequential Halving over root moves (LRN 1.1):
the best two root moves by Layer-B value get a third own ply, with the
opponent branched only if within path distance 3 (Görög's `dist < 3` rule,
GOR 1.2), else playing its model-predicted best reply. About 1,000 leaves,
about 90 ms on the i5 EST.

**Not engaged.** Own-move-only search to depth 3 with the opponent following
its predicted path (Hypersonic OP, ADJ 1.1), leaf `V` with the potential
field term (1.7, term 7) carrying long-range goals. This is where items, the
tiebreak, are won.

**Backup and root rule.** At every joint node
`v(a) = (1 - beta) * min_b v(a, b) + beta * sum_b q(b) v(a, b)`, `beta`
init 0.1 (Görög's `min + 0.1 * avg`, GOR 1.3, here normalised and with the
model `q` instead of uniform). Terminal events are discounted by `0.98^ply`
(earlier kills, later deaths are better, GOR 1.5). Root: deterministic
argmax over SAFE actions at the deepest depth for which all compared moves
have values; ties broken by a fixed order (Stop last when anything else ties,
to avoid idling; Görög chose Stop first, but that was with explicit
anti-deadlock rules, `osf_gorog2019.txt` sec. 2.5). No sampling (CRIT C5).
No transposition table inside the tree (Görög's made play "remarkably
worse", ARX 5.1); only the bomb timeline is cached, which is a pure function.

### 1.6 Opponent model (online, in-game only)

The agent is rebuilt every game (CRIT finding 2), so the model lives in one
game. At every real turn we already have the opponent's 1-ply values
`Q_opp(b)` (the opponent-perspective version of `V`, averaged over our
actions, from Layer A). Model:

`q(b) = (1 - eps - sigma) * softmax(tau * Q_opp)(b) + eps / 6 + sigma * [b == Stop]`

`tau` (rationality) and `sigma` (excess Stop, which catches the template
MCTS's timeouts on the i5, CRIT 1.5 last bullet, and passive agents) are
fitted after every turn by maximum likelihood over the game's observed
opponent actions on a small grid, with a prior pulling to
`tau = 1, sigma = 0.05`; `eps = 0.05`. This is the minimal version of
Albatross's online rationality estimate (LRN 2, https://arxiv.org/abs/2402.03136).
It is used in exactly two places: the `beta` term of the backup and the
opponent's predicted path in non-engaged search. Never in the safety filter.

### 1.7 Evaluation function (initial weights; win = +100)

Terminals: we alive, opponent dead `+100`; we dead, opponent alive `-100 * lambda`
(lambda init 1.0, tuned, see 5.2); both dead `-25` (scores 0 like a draw but
forfeits our remaining winning chances). All discounted by `0.98^ply`.

Non-terminal `V(s)`, our perspective:

| # | Term | Initial weight | Source of the idea |
|---|---|---|---|
| 1 | Own safety: `-90 * lambda * [S_me = 0] + 25 * min(S_me, S_th) / S_th` | `S_th(t)` 30 cells at step 0 falling linearly to 12 at step 650 | dypm clipping for aggression (`osogami` footnote 3) |
| 2 | Kill pressure: `+60 * [S_opp = 0 and no kick escape] + 20 * (1 - min(S_opp, S_th) / S_th)` | as left | hakozaki/dypm opponent survivability (DOCK 3.5 rule 4) |
| 3 | Territory: cells we reach strictly first minus cells they reach first (simultaneous BFS, passable cells) | 0.3 per cell | Tron Voronoi (ADJ 4) |
| 4 | Trap score: `1 - opp_safe_area_r3 / opp_reachable_r3` | 6 | Zhou et al. (ARX 5.8), Agent47 (GOR 2.3) |
| 5 | Items, concave: ammo `4*min(m,3) + 1*max(0,m-3)` (m = max ammo), range `3*min(r-2,3) + 0.5*max(0,r-5)`, kick 6; minus 0.8x the opponent's | as left | Hypersonic capped terms (ADJ 1.1), Görög kick 0.7 > ammo 0.6 > range 0.4 (GOR 1.5) |
| 6 | Pickup count (tiebreak): our `picked` minus theirs | 1 per item | manual p. 7-8 |
| 7 | Potential field `Phi(cell)`: max over targets of `value * 0.9^dist`, one multi-source BFS per root over items, bomb spots that break wood (value `P(item)` times mean item value), and the opponent | 2 | Görög distance pulls (GOR 1.5 terms 13-15), made O(1) per leaf |
| 8 | Wood burned by our bombs within the timeline minus theirs, times `P(item)` | 1.5 | Görög term 4 |
| 9 | Approach pressure: `-w_p(t) * d_wood(us, them) / 10` | `w_p` 0.5 until step 200, linear to 4 by step 600 | CRIT 3.2 (wood-aware distance replaces ring patrol) |
| 10 | Root-only repetition: if the successor's (cells, bombs) hash occurred twice in the last 12 turns | -4 | Görög sec. 2.4, RHINE oscillation breaker (ADJ 2) |

Scale check: a certified kill (+80 from term 2, then +100 terminal when it
lands) dominates every positional term combined (items about 25, territory
at most about 15). Own safety dominates offence: a leaf with `S_me = 0` and
a certified kill scores at most `-90 + 80 = -10` (`lambda = 1`), below any
leaf where we keep room (`S_me >= S_th` gives +25), so the agent does not
walk into a no-escape scenario to set up a kill. Between dying alone
(about -90 to -100) and a double death (-25) it prefers the double death,
which turns a rival's point into a draw.

### 1.8 Anti-draw for 11x11 1v1

Draws are the default outcome between two safe agents (Görög cites a 2019
finalist at 43.6 % ties, `osf_gorog2019.txt`; SimpleAgent mirror ties
5/40, LOC 3). Mechanisms, all inside `V` so they trade against safety
instead of overriding it:

1. Ramp of `w_p(t)` (term 9): early, items and wood; from step 200 on, the
   agent closes in on the opponent through wood.
2. Ramp of `S_th(t)` (term 1): late in the game the agent accepts escape
   routes with fewer cells, which is what makes trap attempts possible.
   This is dypm's clipping made time-dependent.
3. Territory and trap score (terms 3, 4) reward pinning the opponent into
   dead ends, which on these boards are everywhere: agents are connected by
   passage alone in 3 of 3,000 boards (LOC 1.2) and the rigid layout is
   random off the diagonal (CRIT finding 3).
4. Repetition penalty (term 10).
5. No ring patrol: it fails on 98.9 % of 2-agent boards (CRIT finding 3).

### 1.9 Time control

- `t0 = perf_counter()` at `act` entry; `gc.disable()` during `act`,
  `gc.collect(0)` at the start of the next call (ADJ 6.4).
- Layer A always completes first and gives the fallback answer.
- Search budget 300 ms (CRIT C13), checked every 32 leaves; a layer
  iteration that is not complete for every compared root move is discarded
  for comparison purposes (a1k0n, ADJ 4). Hard abort at 380 ms.
- Before starting Layer B or C, predict its cost from the measured
  per-leaf time of this turn times the leaf count; skip if it does not fit
  (tiger engine, ADJ 3).
- Constructor runs a 30 ms calibration; if the per-leaf time implies a
  machine more than 5x slower than the M4, Layer C is disabled for the game.
- For tuning, budgets are in leaves, not milliseconds: `N_i5` = leaves the
  i5 completes in 300 ms, estimated as M4 leaves / 3.4 until measured on a
  Skylake-class machine. Node budgets make tuning games reproducible.

### 1.10 Learning and tuning pipeline

Bottleneck is CPU game simulation, not the GPU (LRN 6, CRIT C6). The MPS
GPU stays idle under this design; I state that as a conclusion, not an
omission.

**L0, infrastructure.** Multiprocessing match runner (12 workers), seeds for
both `np.random` and `random` (items, LOC 1.2), both seats per board,
paired boards, SPRT stopping, logs of W/L/D, self-kills, timeouts, items,
idle fraction, p99 leaf-equivalent time.

**L1, local-outcome regression (Texel style, LRN 7).** Log positions from
3,000 games of the stage-2 agent vs the zoo and itself (about 1M positions).
Labels: `y_kill` = opponent dies within 15 steps, `y_die` = we die within
15 steps. Fit two logistic regressions on the term features of 1.7 (numpy
or scipy). Set the term weights proportional to the coefficients. Compute
EST: games at reduced budget about 1,000/h (LRN 6), 3 h; fit minutes.

**L2, TreeStrap onto deep search.** Veness, Silver, Uther, Blair,
"Bootstrapping from Game Tree Search", NIPS 2009
(https://papers.nips.cc/paper/3722-bootstrapping-from-game-tree-search):
update the evaluation toward the values of a deeper search at every node of
the tree, rather than toward game outcomes; their chess program learned its
weights by self-play with this method. Here: teacher = joint depth 3,
unpruned, no time limit, on 100k positions from L1; student = the linear `V`
at depth 1; least squares over all internal nodes. Compute EST: about 2 to 3 s
per position per core, so 15k to 20k positions/h on 12 cores, about 6 h.
This gives the leaf an approximation of one to two extra plies of tactics,
which is the cheapest way to buy depth on the i5. Gate F9.

**L3, CMA-ES on search parameters.** About 10 parameters regression cannot
set: `beta`, `k_self`, `k_opp`, `S_th` start and end, `lambda`, `R_int`,
`w_p` ramp start and maximum, repetition penalty. Population 10, 240 paired
games per candidate against the pool (previous champion, Görög-port,
stage-1 agent as hakozaki-port, SimpleAgent, template MCTS capped to the
i5-equivalent budget, very_simple_agent, template DQN). EST about 2.4 h per
generation at full `N_i5`, 15 generations about 36 h; early generations at
half budget. Shapeshifter tuned its Battlesnake weights the same way
(ADJ 3) and Osogami tuned the pessimism level by self-play (ARX 5.4).

**L4, network (not planned).** Start only if L2's residual error is large
(the linear `V` explains less than 60 % of teacher-value variance on held-out
positions) and at least 10 days remain. Then: 32x4 CNN regressed on the same
teacher values on MPS (minutes per epoch at 81k samples/s, LRN 6), used only
at Layer-A leaves. Kept only if it wins F11.

## 2. Why this has the highest ceiling

1. **Evaluation quality beat depth in the only head-to-head of 2018's top
   agents.** hakozaki (depth 1 + pessimistic scenario, Java) beat eisenach
   (Görög's 2018 joint max-min, about depth 2, C++) 490 W / 139 L / 371 T over
   1,000 games, and dypm, *single-threaded Python at 100 ms*, beat eisenach
   492 / 403 / 105 (`osogami_1902.10870.txt`, Table 2). A Python agent with
   the scenario evaluator was competitive with a multithreaded C++ searcher.
   Layer A reproduces that design exactly, so the floor of SMS is the 2018
   winner's decision rule with exact rules and full observability.
2. **Depth plus fidelity won the next year.** Görög's 2019 win came mainly
   from fixing simulator bugs and keeping joint max-min with selective
   branching (`osf_gorog2019.txt`, ARX 5.1; GOR 1.3). Layer B adds Görög's
   one extra joint ply on top of the stronger leaf. hakozaki's dead
   `_2step` classes (DOCK 2) show they tried depth 2 in Java at 90 ms and
   did not ship it; we have 300 ms, a two-player matrix (36 instead of
   1,296 joint actions at the root, CODEX), and the gate F4 decides.
3. **Exact backward induction wins when the evaluation is good** (Bošanský
   et al. 2016, ADJ 6.2), and Tron's winner says the same in practice
   (a1k0n, ADJ 4). SMS puts the effort into the evaluator, then searches
   exhaustively where it is affordable.
4. **Pessimism is tuned, not avoided.** Pessimism 0 to 3 lifted dypm from
   36.9 % to 77.8 % wins against its pessimism-0 self; 3 to 4 traded 0.9
   points of losses for 5.6 points of ties (`osogami_1902.10870.txt:593-600`,
   CRIT finding 4). Two separate levels (`k_self`, `k_opp`) plus `beta` and
   the `S_th` clip let tuning find the point on that curve that suits a
   draw = 0 scoring.
5. **The lean simulator is what makes depth 2 affordable.** With the
   framework step plus lean copy (24 us on the M4, about 80 us on the i5),
   a 10-step scenario rollout per leaf costs about 0.8 ms, so only about
   370 leaves fit in 300 ms: Layer A only. With the bitboard timeline cached
   per bomb set and about 80 us per leaf, about 3,700 leaves fit (EST).
   That factor of ten is the whole difference between hakozaki and
   hakozaki-plus-one-ply.
6. **It weakly dominates its components.** If Layer B or C does not help,
   the gates switch them off and SMS is the Osogami agent; if the opponent
   model does not help, `beta * E_q` becomes `beta * mean`, which is Görög's
   rule. Nothing in the design can only be removed by rewriting it.
7. **Learning goes where evidence shows gains per hour:** regression and
   bootstrapped weights (Texel, TreeStrap) and game-based tuning of a few
   parameters, not a play-time network that would cost 15 to 25 leaf
   evaluations per forward pass on the i5 (LOC 6: 0.6 to 2.2 ms per sample
   EST for 4x64 to 8x64 versus about 80 us per leaf).

## 3. Staged build order

Each stage ships on its own and must beat the previous stage before the next
starts. "Beat" means: SPRT or at least 1,000 paired games (both seats) at
`N_i5` leaves, score `W - L` higher with the 95 % interval excluding zero,
no increase in self-kill rate, zero timeouts at 1/3.4 of the M4 budget, and
a higher bootstrapped probability of winning a 5-agent single-game group
(CRIT 3.1).

| Stage | Content | Ships as | Gate to pass |
|---|---|---|---|
| S0 | Lean simulator + fuzz tests, state tracker, exact (cell, time) safety filter, greedy potential-field planner (items, wood, approach) | Round 1 entry (deadline 07.12.26, CRIT 3.1) if ready, else the template with our filter in front | F1, F2, F3 |
| S1 | Layer A + scenario evaluator + full `V` (terms 1-8) | first real agent ("hakozaki in Python") | beats S0; 0 self-kills attributable to filter errors in 2,000 games |
| S2 | Görög-port sparring partner (GOR 1.9 pseudocode on our simulator, frozen-agent leaf, same 300 ms) | not shipped; benchmark only | port matches frankfurt's decisions on hand-built states |
| S3 | Layers B and C, interaction test, iterative deepening, Sequential Halving | agent | F4, and beats S1 vs the Görög-port |
| S4 | Anti-draw ramps, territory, trap score, repetition (terms 3, 4, 9, 10 and the `S_th` ramp) | agent | F8 |
| S5 | Online opponent model in the `beta` term and the far-mode prediction | agent | F7 |
| S6 | L1 regression, L2 TreeStrap, L3 CMA-ES | agent with tuned weights | F9, F10 |
| S7 | Optional L4 network | agent | F11 |

S4 sits after S3 because anti-draw terms must be tuned against the search
that will use them; S4 can move before S3 if F4 fails.

## 4. Falsification experiments

| # | Claim | Experiment | Kill threshold |
|---|---|---|---|
| F1 | Simulator is exact | 10^6 fuzzed transitions, 10^4 50-step rollouts vs `ForwardModel.step` | any mismatch blocks all later stages |
| F2 | Leaves are cheap enough for depth 2 | median leaf cost on the M4 at busy states (top 1 % by bombs + flames) | leaf > 40 us on the M4 (> about 135 us on the i5): drop Layer C; leaf > 70 us: drop Layer B, ship S1-style |
| F3 | Safety filter is sound under its model | on 10^5 states, exhaustive 3-ply joint search with true rules confirms that every SAFE action has a survival continuation against every opponent sequence that places no bomb after ply 1 | any counterexample blocks S1 |
| F4 | Depth beats evaluation alone at equal time | S3 vs S1, 2,000 paired games at `N_i5`, plus both vs Görög-port and the zoo | S3 must gain at least 4 points of `W - L` head to head and at least 2 points vs the Görög-port, with no zoo loss rate increase above 0.5 points; otherwise ship S1 + S4 and spend time on the evaluator |
| F5 | Scenario leaf beats Görög's frozen-agent leaf | S1 vs the same Layer A with GOR 1.4 leaf | scenario leaf must win at least 55 % of decisive games; if not, the core premise from Osogami Table 2 does not transfer to 1v1 FO |
| F6 | Moderate pessimism helps in 1v1 FO | sweep `k_self` in {0, 1, 2, 3, 4, 6} vs fixed pool | expect an inverted U; if `k_self = 0` is best within noise, remove body-block spreading and document |
| F7 | Opponent model adds strength | S5 vs S4 (uniform mean in the `beta` term), pool plus two held-out agents not used in development | at least +2 points of win rate vs the pool, no held-out loss rate increase above 0.5 points; else remove |
| F8 | Anti-draw converts draws, not into losses | S4 vs S3 against a "turtle" (S3 with `w_p = 0`, `S_th` fixed high) and vs the pool | relative draw reduction at least 30 % with loss increase at most 1 point; and Stop-fraction and unique-cells-per-20-steps logged |
| F9 | Tuning helps on unseen opponents | tuned vs hand weights on held-out opponents | at least +3 points of `W - L`; else keep hand weights |
| F10 | Gains survive the tournament format | bootstrap 10^5 five-agent single-game groups from per-pairing W/D/L rates | P(win group) must rise at every stage; this, not mean win rate, is the ship criterion |
| F11 | A net pays for itself | S7 vs S6 at equal wall-clock on an x86 Skylake-class proxy | at least +3 points of `W - L` and p99 move time < 400 ms; else no torch in the zip |

## 5. Disagreements

### 5.1 With Codex's blind proposal (`council/codex-r1-blind.md`)

1. **Simulator.** Codex keeps `ForwardModel.step` with a lean copy (24 us on
   the M4) and optimises "if profiling justifies it" (CODEX "State and
   simulator"). At about 80 us per step on the i5 that buys Layer A and
   little else (section 2 item 5). The lean simulator is not an optimisation,
   it is the precondition for any depth; it belongs in stage 0.
2. **Mixed root strategy.** Codex samples the root move from a regret-matching
   solution (CODEX "Search" 4). Every relevant data point favours deterministic
   play: Görög's random tie-break was worse, Boney found deterministic final
   moves better, Lanctot found deterministic strategies better on large Tron
   boards (CRIT C5, ADJ 6.2). Student opponents do not model us, so
   unpredictability buys nothing and costs value.
3. **Opponent portfolio of three hand-written styles.** Each style is a
   policy to write, run inside the search and justify in the interview, with
   no evidence that three styles beat one fitted parameter. My model reuses
   values the search already computes and fits `tau` and `sigma` online,
   which also catches template-MCTS timeouts (CRIT 1.5).
4. **Beam over our moves against predicted opponents in the engaged phase.**
   A beam with predicted opponent sequences has no worst case; Hypersonic's
   own forum winners warn that prediction fails where blocking risky moves
   works (ARX 2 item 6), and Pommerman's body blocking and kicks punish
   prediction errors more than Hypersonic (CRIT C11). I use joint max-min
   when engaged and prediction only when not engaged.
5. **Lexicographic objective with wide gaps.** It prevents the trade-offs
   that tuning has to find (how much own escape room to give up for trap
   pressure). A weighted sum whose scale is checked (1.7, scale check) keeps
   the priority order and remains tunable.
6. **Test thresholds.** "Draw rate below 10 %" against the zoo is not a
   meaningful target against safe agents, and "500 paired games per
   opponent" measures mean win rate rather than group-advancement
   probability (F10).

Agreements: exact root joint matrix, timed survival solver as a hard
filter, no network at play, a hard deadline with a fallback computed first.

### 5.2 With the completeness critic (`completeness-critic.md`)

1. **"Never lose first, win second" (CRIT 3.1).** In a group, my win is +1
   for me; my loss is +1 for one of several rivals, which matters only if
   that rival competes with me for the cutoff. With four rivals the loss
   weight is plausibly below 1, not above. Timeouts, crashes and self-kills
   are different: they are pure losses with no upside and must be zero. I
   keep `lambda` as a tuned parameter (init 1.0) and let F10 set it from
   simulated groups instead of fixing it by intuition.
2. **Candidates A, B and C as alternatives (CRIT 5).** A and B are not
   rivals: A is the best leaf evaluator, B is the best way to spend leftover
   time. The discriminating experiment is F4 (A vs A plus depth) rather
   than A vs B, and F5 tests B's leaf against A's directly. C (beam) is
   absorbed as the non-engaged mode only.
3. **Hypersonic's opponent-prediction gain.** I agree it is weak evidence
   (CRIT 1.3, C11), which is why prediction is confined to the non-engaged
   phase and the `beta` term, and gated by F7.
4. **Agreed and adopted:** 801 steps with our own counter (C1), deterministic
   play (C5), 300 ms default (C13), 3.4x i5 factor until measured
   (finding 5), no ring patrol (finding 3), pessimism tuned not avoided
   (finding 4), robustness metrics per pairing.

## 6. Open items that change this design

- Tutors: how the 500 ms is enforced and whether `__init__` time is limited
  (affects the 30 ms calibration); memory per process.
- A real Skylake-class timing of the leaf (F2) sets whether Layer C exists.
- Whether the tournament runs both seats per pairing (boards are not
  seat-symmetric, LOC 1.2).

## Sources

Local reports: `docs/research/completeness-critic.md` (findings 1-5, C1, C5,
C11, C13, 3.1, 3.2), `local-rules-and-speed.md` (1.2-1.10, 5.2, 5.3, 6),
`gorog-and-fsmts-code.md` (1.2-1.5, 1.9), `docker-agents.md` (2, 3.3-3.5),
`arxiv-sweep.md` (2, 5.1, 5.4, 5.5), `adjacent-games.md` (1.1, 3, 4, 6.2,
6.4), `learning-hybrid.md` (0.3, 1.1, 2, 6, 7), `github-sweep.md` (spec for
the exact filter), `council/codex-r1-blind.md`.
Primary texts read this session (scratch copies):
`arxiv-sweep/txt2/osogami_1902.10870.txt` (sec. 3.3, 4.1 Table 2, 4.2),
`arxiv-sweep/txt2/osf_gorog2019.txt` (sec. 2.1-2.6).
Framework: `FW/characters.py:140-148`, `FW/envs/v0.py:323-354`,
`student_agents/heuristic_agent/heuristic_agent/heuristic_agent.py:29-32`.
Web: [Veness et al., Bootstrapping from Game Tree Search, NIPS 2009](https://papers.nips.cc/paper/3722-bootstrapping-from-game-tree-search),
[Albatross, arXiv 2402.03136](https://arxiv.org/abs/2402.03136),
[Osogami and Takahashi, arXiv 1902.10870](https://arxiv.org/abs/1902.10870),
[Görög, OSF 6ty43](https://doi.org/10.31219/osf.io/6ty43),
[Kowalczyk et al., arXiv 2203.09608](https://arxiv.org/abs/2203.09608).

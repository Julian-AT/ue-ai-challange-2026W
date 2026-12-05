# Council round 1: the "win the actual tournament" proposal

Author: Claude (tournament lens). Date: 2026-12-05. Read first: the
completeness critic (`docs/research/completeness-critic.md`, short CRIT),
then LOC, GOR, DOCK, ARX, ADJ, GH, LRN as named in CRIT, and Codex's blind
proposal (`council/codex-r1-blind.md`, short CODEX). `FW/` =
`pommerman_students/pommerman/`, `SA/` = `pommerman_students/student_agents/`.

New evidence in this document: a field baseline I ran this session
(section 1.2). Script: `/private/tmp/claude-501/s/701272290349/scratchpad/tournament/field.py`
(imports the course framework read only; scratch, not durable).

## 0. Summary

Ship a **safety-first, deterministic, 1-ply joint-action agent in the style
of Osogami's hakozaki, with three additions: a depth-2 joint survivability
tree that switches on only in close quarters, a time-indexed goal planner
for items and wood, and a wood-aware hunt schedule against draws.** Use the
framework's own `ForwardModel.step` for every agent-involving transition
(exact by construction) and write only the agent-free bomb timeline and the
reachability code ourselves. No learned component at play time, no torch
import, no mixed strategies, no opponent-type modelling.

The reason is the field. Template-derived agents kill themselves in a third
to two thirds of their games even against an opponent that never moves
(section 1.2). In a one-game-per-pairing group stage, an agent that never
dies collects those points for free, an agent that dies once can drop out,
and the item tiebreak decides between agents level on points. Every
component below is judged by whether it raises P(advance from a 4 to 6
agent group), not by mean win rate against SimpleAgent.

## 1. What the tournament rewards, and what the field looks like

### 1.1 Format (sourced)

- Group stages of 3 to 6 agents, one game per pairing in early stages, two
  in the final stage (CRIT finding 1; Shlok WS2025 README "Other stats":
  R3 stage 2 was 6 agents and 10 games, i.e. 5 opponents x 2).
- Point only for a win with the opponent destroyed, draw 0, tiebreak total
  items collected (`AI_challenge_Manual.pdf` p. 8). An opponent suicide is a
  win for us.
- "Exceeding the time limit is equal to sending a Stop move, exceeding
  memory loses the game" (manual p. 7). Grading also checks that the agent
  "runs without syntax, runtime or timeout errors" (slides p. 7).
- Fresh agent object per game (manual p. 5; `SA/groupXXX/groupXXX/groupXXX_agent.py`
  docstring: "an object of this class will be created for every game").
- Round 1 deadline 07.12.26 (slides p. 6), Round 1 special goal "collecting
  more than 10 power-ups" (slides p. 7).
- A game ends the moment one agent dies (`FW/forward_model.py:590-598`), so
  **items stop accumulating when anybody dies**. Against suicidal opponents
  the item count is capped by how fast we collect in the opening.

### 1.2 The field, measured (this session)

`PommeFFACompetition-v0`, 2 agents, seats alternated, M4 Pro. "Statue"
always plays Stop. Template MCTS is `SA/heuristic_agent` with its 0.45 s
loop replaced by 0.13 s, i.e. its i5 budget at the 3.4x factor of CRIT
finding 5.

| Pairing (A vs B) | n | A wins | A losses | timeout draws | double deaths | A items/game | mean / median length |
|---|---|---|---|---|---|---|---|
| VerySimpleAgent vs statue | 100 | 36 | **62** | 0 | 2 | 7.88 | 160 / 157 |
| SimpleAgent vs statue | 100 | 50 | **38** | 2 | 10 | 8.80 | 300 / 267 |
| Template MCTS (0.13 s) vs statue | 24 | 13 | 2 | 9 | 0 | 6.42 | 463 / 410 |
| VerySimpleAgent vs VerySimpleAgent | 100 | 50 | 48 | 0 | 2 | 5.05 | 121 / 113 |
| SimpleAgent vs VerySimpleAgent | 100 | 66 | 31 | 0 | 3 | 4.29 | 143 / 135 |
| SimpleAgent vs SimpleAgent | 100 | 38 | 48 | 8 | 6 | 5.94 | 265 / 180 |
| Template MCTS (0.13 s) vs VerySimpleAgent | 24 | 16 | 6 | 0 | 2 | 3.50 | 136 / 132 |
| Template MCTS (0.13 s) vs SimpleAgent | 24 | 12 | 9 | 1 | 2 | 5.04 | 222 / 178 |

Against the statue every A loss is a suicide (the statue never bombs).
What this means for design:

1. **Pure safety already beats the BFS templates.** A statue beats
   VerySimpleAgent 62 to 36 and roughly breaks even with SimpleAgent
   (38 vs 50). An agent that never dies and also dodges is strictly better
   than a statue.
2. **Pure safety loses to the MCTS template.** Template MCTS walks up and
   bombs a static target: 13 kills in 24 games, 9 draws. So the safety
   filter must model the opponent's bomb now and its body blocking, and we
   need a real attack to convert the many draws a careful MCTS template
   produces. It is not safe either: against the BFS templates it dies in
   8 and 11 of 24 games (losses plus double deaths), so pressure on it
   pays.
3. **Games against template agents are short** (median 113 to 267 steps
   when both are templates). Items must be collected early; the tiebreak
   is won in the first ~150 steps, not by farming until step 800.
4. **VerySimpleAgent collects ~5 items per 100 steps** against a statue
   (7.88 in 160 steps). That is the bar for our opening item rate.

The real field also contains students who fixed suicides (Shlok's V3 went
from 21/25 to 5/14 after "safety measures", GH "JKU student repos"), DQN
template agents (`SA/learning_agent`), and MCTS variants that keep the
template's joint-action `choose()` (GH: saba-zia, ZekReshi). Against the
improved ones, draws are the default outcome and the attack and item terms
decide placement.

## 2. The design

### 2.1 Layers, cheapest first

```
act(obs):
  t0 = perf_counter(); gc.disable()
  obs = obs[0] if tuple
  tracker.update(obs)                         # 2.2, < 1 ms
  state = tracker.to_fm_state()               # framework objects, exact
  R1 = joint_1ply(state)                      # 2.4/2.5: <= 36 FM.step + leaves
  fallback = best_by_safety(R1)               # always available from here on
  if in_contact(state) and time_left():       # 2.5
      R2 = joint_2ply_survival(state, R1)     # per root action, anytime
  a = decide(R1, R2, planner(state))          # 2.5-2.8, deterministic
  return int(a)                               # guard: any exception -> fallback
```

### 2.2 State tracking (exact where observable, bounded where not)

Kept in the agent instance for one game only (fresh object per game).

- **Own step counter** incremented per `act`; do not trust `obs['step_count']`
  (lags by one, LOC 1.9).
- **Bomb ownership.** A bomb with `bomb_life == 9` under an agent's cell is
  that agent's (LOC 1.10). Match last turn's bombs to this turn's by
  (position plus moving direction, life minus 1, strength) to carry the
  owner through kicks; a chain or a kick that breaks matching gives owner
  "unknown", which in the FM state gets the opponent as bomber (pessimistic
  for their ammo, harmless for ours since our ammo is observed).
- **Opponent stats as intervals [estimate, upper bound]:**
  - `blast_strength`: start 2; +1 on an observed IncrRange pickup; set
    exactly from `bomb_blast_strength` of every bomb they lay.
  - `ammo_max`: start 1; +1 on observed ExtraBomb pickup; also
    `max(ammo_max, live bombs owned)` (GOR 1.7). Current ammo =
    `ammo_max - live owned bombs`.
  - `can_kick`: observed Kick pickup, or a kick observed (a bomb leaves the
    cell the opponent just entered in the opponent's move direction, Gorog
    OSF sec. 2.1).
  - **Blind pickup** (LOC 1.8 case 20, GH sim-agent): the opponent enters a
    former-wood cell whose `flame_life` was 1 last turn. Then raise every
    upper bound by one item (`bs_hi += 1`, `ammo_hi += 1`, `kick_hi = True`);
    the next bomb they lay resets `bs` exactly.
  - Safety computations use the upper bounds, attack computations the
    estimates. Under full observability this is near exact (GOR 4 table:
    "exact under full observability" except the blind case).
- **Item bookkeeping**: own pickups (we landed on a power-up cell of the
  previous board, or our stats rose after a blind pickup), items revealed so
  far, wood remaining, giving `P(item | wood) = (20 - revealed) / wood_left`
  (LRN 0.3).

### 2.3 Simulator scope: as little new simulator as possible

The biggest single risk named by every report is a fidelity bug (GOR
"Takeaway", ARX 5.1 Gorog's "biggest improvement ... fixing some bugs in
the underlying C++ simulator", CODEX "Any mismatch blocks the design").
My design needs only two kinds of transitions:

1. **Joint steps with agents** (1 or 2 plies): use `FW/forward_model.py`
   `ForwardModel.step` itself on a lean-copied state, as the template does
   (`SA/heuristic_agent/heuristic_agent/node.py` `_forward`). Exact by
   construction, kicks and collisions included. Our state builder must set
   what the template gets wrong (`SA/heuristic_agent/heuristic_agent/game_state.py`
   lines 9-15): flame life from `flame_life - 1`, bomb `moving_direction`
   from the observation, tracked ammo/strength/kick, owners as bombers,
   `items = {}`. Cost: LOC 5.1 measured 14 to 24 us per lean copy plus
   step on the M4, so about 50 to 85 us on the i5 at 3.5x.
2. **Agent-free bomb timeline** (no agents, no new bombs, no kicks after the
   searched plies): our own lean code, ~80 lines: bomb ticks, moving bombs,
   chains, wood to flame to passage, flame expiry, T = 13 steps (max fuse 9
   plus 3 flame steps plus 1). Output per step a bitboard of lethal cells
   and of blocking cells. Successors with identical bomb/flame/wood sets
   share one timeline (DOCK 3.8), so a turn computes at most a handful.

The general-purpose lean full-rules simulator (LOC 5.2) is **not** on the
critical path. It becomes worth building only if falsification test F6
shows depth-2 search is too slow with `FM.step`.

### 2.4 Safety filter (hard, exact given the model, with an explicit ladder)

Survivability of agent X in a leaf state (Osogami's pessimistic scenario,
hakozaki variant, DOCK 3.4):

- Run the agent-free timeline from the leaf.
- Time-indexed reachability for X over (cell, t), t = 0..T, through cells
  that are passable at t+1 and not lethal at t+1, Stop allowed (fixes the
  Borealis "no waiting" hole, GH holes 2 and 5).
- The other agent Y is a pessimistic body blocker: Y can occupy any cell it
  reaches within `k` steps (dypm "pessimism level", Osogami sec. 3,
  `osogami_1902.10870.txt:296-300`); a cell X needs at time t that Y can
  reach by t is contested.
- `S_X` = sum over cells safe for X at T of `4^(c - T)` where c is the
  earliest contest time (hakozaki `rateLevelSingle = 4`, DOCK 3.7). 0 means
  dead in every continuation.

Root action classes, best first (lexicographic, never traded against
goals):

| Tier | Condition for our action a |
|---|---|
| 3 | close quarters: depth-2 worst case `min_b1 max_a2 min_b2 S_self >= theta`; otherwise tier 2 rule with `k` |
| 2 | depth-1 worst case `min_b S_self(a, b) >= theta`, `theta = 1.5` (hakozaki `usualThreshold`) |
| 1 | `min_b S_self(a, b) > 0` |
| 0 | relaxation ladder: recompute with `k = 1`, then `k = 0` (Y frozen), then Y absent; pick max `S_self` |
| -1 | nothing survives in any model: pick the action that survives the largest number of opponent replies, ties by latest death step |

Rules: any action where we die in the joint step itself for some opponent
reply is tier -1. Bombing is judged like any other action (our new bomb is
in the timeline); no "Stop must be safe first" gate (GH hole 10). The
filter uses opponent upper bounds (2.2). `k` starts at 3 (Osogami's tuned
optimum: wins 36.9% to 77.8% for levels 0 to 3, `osogami_1902.10870.txt:593-600`).

### 2.5 Decision layer

**Choice: hakozaki-style 1-ply joint matrix (always) plus a Gorog-style
depth-2 joint tree on survivability only, in close quarters.** No beam, no
MCTS.

- **Depth 1 (every turn).** All legal joint actions, at most 36 (moves into
  rigid, wood or off-board are Stop duplicates and are dropped; Bomb
  dropped without ammo or on a bomb, as `FW` treats it as a no-op, LOC 1.3).
  For each successor compute `S_self`, `S_opp`, terminal flags.
- **Depth 2 (only if "in contact").** Contact = wood-aware path distance
  between agents <= `max(bs_self, bs_opp_hi) + 3`, or the opponent can kick
  and a bomb is within 3 cells of us. Gorog branches the enemy fully only
  within distance 3 and one ply within 10 (GOR 1.2, 1.9); Battlesnake's
  IDAPOS uses the same locality idea (ADJ 3). Per root action, in the order
  of depth-1 preference: expand all (b1, a2, b2), leaf = `S_self`, `S_opp`.
  Typical branching 4 to 5 per agent gives 256 to 625 leaves per turn,
  worst case 1296.
- **Kill detection** from the same tree: `Kill(a1) = min_b1 max_a2 min_b2
  [S_opp = 0 and S_self >= theta]`. At depth 1 alone: `min_b [S_opp(a,b)
  = 0 and S_self >= theta]`. A forced kill in tier >= 2 is played
  immediately (Hypersonic first-move pruning with kill forcing, ADJ 1.1:
  FMP alone 19.0% to 45.0% wins vs vanilla).
- **Root rule: deterministic.** Among actions of the best non-empty tier,
  maximise the weighted value V(a) of 2.6. Ties by fixed order
  (continue current planned path, then Up, Down, Left, Right, Stop, Bomb).
  Own safety is worst case (min over opponent replies); opponent outcome is
  the average over its legal replies (Osogami sec. 3.3; Gorog's
  `min + 0.1 * avg` is the same pattern, GOR 1.3). No sampling, no regret
  matching (section 6).
- **Anytime.** Depth 1 always completes first (it is cheap). Depth 2 runs
  per root action; an action whose depth-2 result is missing at the
  deadline can be tier 2 at best, never tier 3. This avoids Gorog's serial
  truncation bias (GOR 1.1) without iterative deepening machinery.

### 2.6 Evaluation (weights in "item units": 1.0 = one useful power-up)

| Term | Definition | Initial weight / value |
|---|---|---|
| Forced kill | 2.5 | play immediately |
| Opponent dies, we survive, in the 1-ply successor for every reply | | +1000 |
| Attack | `1 - mean_b S_opp(a,b) / S_opp(now)`, clipped to [0, 1] | farm 1.0, hunt 3.0, pressure 5.0 |
| Safety margin | `min(min_b S_self, 8) / 8` (clip = dypm's "clip own survivability to be more aggressive", ARX 3) | 1.0 |
| Item value, ExtraBomb | ammo_max 1 to 2: 1.0; 3 to 4: 0.5; more: 0.2 | concave, after Hypersonic's capped terms (ADJ 1.1) |
| Item value, IncrRange | bs 2 to 3: 1.0; 4 to 5: 0.4; more: 0.1 | |
| Item value, Kick | first: 1.5; later: 0 | all three field templates ignore moving bombs (2.8) |
| Tiebreak value | every pickup, any type | +0.3 |
| Goal pull | `max_targets value * 0.9^d(a)`, d = time-indexed safe path length after a | 1.0 |
| Bomb spot value | for a cell: sum over wood the blast would break of `0.1 + P(item) * 0.8`, +0.5 if the wood lies on the wood-aware shortest path to the opponent (hunt and pressure only) | via goal pull; Bomb action realises it |
| Useless bomb | bomb that breaks no wood and lowers no `S_opp` | -0.2 |
| Item burn | our blast covers a visible item, or a former-wood cell about to reveal | -(item value) |
| Contested item | target the opponent reaches strictly first (time-indexed BFS) | value x 0.5 |
| Repetition | (own pos, opp pos) equals 6 and 12 turns ago and a repeats the move of 6 turns ago (Gorog F:204-205) | -0.3 |
| Revisit | per visit of the destination cell in the last 20 steps | -0.05 |
| Idle | a = Stop | -0.01 (Gorog F:200) |

The weights are initial guesses for an offline SPSA/CMA-ES pass on at most
8 parameters (`k`, `theta`, the three attack weights, goal discount, kick
value, contest factor) with a tournament-format fitness (5.7). No Texel
fitting, no net.

### 2.7 Anti-draw for 11x11 two-agent boards

Gorog's second-ring patrol is invalid here (98.9% of course boards have a
rigid wall on that ring, CRIT finding 3, `critic/ring.py`), and agents are
connected through passage alone in 3 of 3000 boards (LOC 1.2). Mechanism:

1. **Phase schedule by own step counter.**
   - Farm, t < 150 or while bomb spots with expected value > 0.3 remain
     within 8 steps and the opponent is not in contact: items and wood.
   - Hunt, 150 <= t < 550: attack weight 3, breach bonus on.
   - Pressure, t >= 550: attack weight 5, approach target worth 1.0.
   The safety tiers never change with the phase (section 3 explains why).
2. **Wood-aware progress measure** (CRIT 3.2): BFS cost passage 1, wood
   1 + 10 (one bomb cycle), bomb 3, rigid impassable. In hunt and pressure
   the planner gets a target "a safe cell at wood-aware distance <=
   `bs_self` from the opponent" and the breach bonus on wood along that
   path. This replaces Gorog's ring and Hypersonic's centre pull.
3. **Trap geometry.** Gorog's dead-end map (GOR 1.6) costs < 1 ms: +0.3 in
   hunt if the opponent stands on a dead-end path and we are on its only
   exit side; the attack term and kill detection do the rest.
4. **Kicks as the main killing tool against the field.** A kicked bomb
   travels and stops next to the target (LOC 1.5, case 8). Its effect is in
   the exact joint step and the timeline, so no special code is needed
   beyond valuing Kick highly.
5. **Repetition and revisit penalties** (2.6) against oscillation, which
   RHINE found to be the main cause of non-terminating games (ADJ 2: 11 to
   0 of 300).

### 2.8 Item strategy for the tiebreak

- Items stop counting when anyone dies (1.1) and template games last 113 to
  410 steps median (1.2). So the opening is an item race: target wood
  clusters (bomb spots breaking 2+ wood first), take ExtraBomb early (more
  bombs in flight clears wood faster), keep the bomb cycle busy.
- Step into `flame_life == 1` former-wood cells: safe by the rules and the
  item is picked up unseen (LOC 1.7, 1.8 case 20). The timeline knows the
  exact flame expiry, so the planner can target "item appears here at t"
  with value `P(item) * mean item value`.
- Never blow up a visible item with our own bomb (item burn term).
- Do not delay a kill to farm items: one win outweighs any plausible item
  difference (Shlok's whole final stage was 54 items in 10 games).
- Kick ranks first among item types because VerySimpleAgent ignores
  `bomb_moving_direction` (it reads only life and strength,
  `SA/very_simple_agent/very_simple_agent/very_simple_agent.py:25-38`),
  SimpleAgent ignores it (LOC 3), and the MCTS template sets every bomb's
  `moving_direction` to None (`SA/heuristic_agent/heuristic_agent/game_state.py:42`). A kicked
  bomb is invisible as a moving threat to all three.

### 2.9 Time control, robustness, memory

- Budget: hard internal deadline 250 ms from `act` entry, checked every 16
  leaves with `time.perf_counter()` (ADJ 6.4). Expected cost on the i5:
  depth 1 about 36 x 85 us plus leaves, under 10 ms; depth 2 in contact
  roughly 40 to 120 ms (estimate from LOC 5.1 times 3.5, UNVERIFIED until
  measured). The deadline is a guard, not the operating point, so a slower
  than expected i5 or a contended host degrades depth 2 only.
- `gc.disable()` during `act`, `gc.enable()` before return (ADJ 6.4); no
  persistent tree or transposition table (Gorog disabled his TT, ARX 5.1).
- Top-level guard: `act` returns the precomputed fallback (or a
  statically safe move computed from the danger map) if any exception
  escapes. This is handling, not swallowing: a runtime error is a graded
  failure (slides p. 7) and an unplayable game.
- Accept a tuple observation (`SA/check_submission.py` passes `env.reset()[0]`,
  LOC 1.10). Return a plain `int`.
- No torch, no numpy in hot loops (LOC 5.2: element-wise numpy is 7 to 20x
  slower than lists). Memory is the framework import (~120 MB, LOC 6) plus
  a few MB.

### 2.10 Learned component: none at play time

Offline only: SPSA or CMA-ES over the 8 parameters of 2.6 against the zoo,
fitness from simulated group stages (5.7). Reasons: torch costs ~130 MB
RSS of a 500 MB budget whose accounting (per process or shared with the
opponent) is unknown (LOC 6, CRIT 1.3); x86 latency is unmeasured (LOC 6,
LRN 5); a net is the hardest part to defend in the interview; and no
evidence shows a net beating a hand evaluation at equal wall clock in this
setting (LRN 1.4, "UNVERIFIED inference").

### 2.11 Build order against the real deadlines

1. By Round 1 (07.12): tracker, FM-based 1-ply joint matrix, agent-free
   timeline, safety tiers 0 to 2, goal planner for items and wood, guard
   and deadline. This alone is a "safe item farmer": it collects the
   template agents' suicides and meets the 10-power-up goal.
2. Round 2: depth-2 survivability tree and kill detection, attack term,
   phase schedule, wood-aware breach, falsification tests F1 to F6.
3. Final: parameter tuning with tournament-format fitness, held-out
   opponents, i5-proxy timing and Linux x86 memory measurement.

## 3. Why this maximises expected placement

Model a group stage as one game per opponent. Our points = sum over
opponents of P(opponent dies and we do not). Split that per opponent into
(a) the opponent's own suicide rate given we never die, (b) our kill rate
when they do not suicide, minus nothing for draws, while each of our
deaths gives a direct rival a point.

- **Against the template BFS family** (VerySimpleAgent, SimpleAgent-like,
  most "improved heuristic" submissions), (a) dominates: 38% to 62%
  suicide against a statue (1.2), and more under the pressure of an agent
  that body-blocks their escape (the attack term rewards exactly that). The
  marginal value of deeper search here is near zero; the value of zero
  self-kills is the whole result.
- **Against template MCTS** (mid-field, GH "JKU student repos"), the threat
  is the opponent's bomb next to us and body blocking. The 1-ply joint
  matrix over its Bomb action plus contact pessimism and the depth-2 tree
  in contact is the minimum that handles it; the 37% draw rate it shows
  against a statue says it is beatable but not suicidal, so (b) matters and
  kicks plus kill detection deliver it.
- **Against DQN template agents**, typically erratic and suicidal; the
  safety filter suffices.
- **Against strong, safe students** (the agents we must beat to win the
  final), most games are draws; the item tiebreak and the hunt schedule
  decide. The opening item rate target (5.8) and the late attack weights
  target exactly this.

Why safety tiers are not relaxed for anti-draw: with one game per pairing,
a loss is a swing of one point to a direct rival, a draw is neutral, and a
win is one point to us. Relaxing safety helps only where P(extra kill) >
P(extra death); CRIT 2 ("Draw contempt values... no Pommerman evidence")
and Weil's "overly defensive" explanation being a hypothesis (CRIT 3.3)
mean there is no data supporting the trade. The attack weights are the
anti-draw knob; the tiers are not.

Why the cheap core is a placement argument, not a compromise: the i5
factor is unmeasured (CRIT finding 5: plan for 3.5x), the harness's timing
semantics are unknown (CRIT 1.3), and a timeout is a Stop move that can
walk us into our own blast. A design whose normal operating point is 10 to
120 ms has a 2x to 20x margin; a design that needs 300 ms of search to be
safe has none. Deterministic play also minimises variance, and in a
one-game format the stronger agent wants low variance.

## 4. Top 5 risks and mitigations

| # | Risk | Mitigation in the design | Detection |
|---|---|---|---|
| 1 | Self-kill from a threat outside the model: the opponent's bomb at ply 2+ after it moves, kick chains, body blocking in corridors | Contact pessimism level k; depth-2 joint tree in contact; tiers; upper-bound opponent stats; fallback ladder instead of "Stop" | F2, F3: every own death in testing is replayed and classified |
| 2 | Timeouts or crashes on the i5 / unknown harness (Stop moves, runtime errors, memory) | Cheap core, 250 ms guard, depth 2 optional per root action, exception guard, no torch, tuple obs handled | F5, F6, check_submission, Linux x86 container run |
| 3 | Draws against safe students (0 points, decided by items) | Phase schedule, wood-aware breach, kill detection, kick valuation, dead-end trap term, opening item race | F4, F7 |
| 4 | State-tracking error (missed blind pickup, wrong owner after a kick chain) underestimates the opponent's blast | Interval stats with upper bounds for safety; exact reset on the next laid bomb; tracker unit tests from logged games | F1b |
| 5 | Overfitting to a template zoo that does not represent the real field | Zoo includes held-out agents (random-legal, bomb spammer, chaser, our own variants with attack off, a DQN), per-opponent worst case gates rather than means, tournament simulation fitness | F7 per-opponent gates |

## 5. Falsification experiments and thresholds

All matchups: seats alternated, paired seeds (walls via `reset(seed)` and
items via `random.seed`, LOC 1.2), M4 budget scaled by 1/3.5 for an i5
proxy until real Skylake timing exists.

| ID | Component | Experiment | Keep if | Change or abandon if |
|---|---|---|---|---|
| F1a | FM-state builder | Rebuild the state from obs t, apply the true joint action with `FM.step`, compare to obs t+1 (excluding hidden-item reveals) over 100k transitions from zoo games | 0 mismatches | any mismatch: fix before anything else |
| F1b | Agent-free timeline | Differential test vs `FM.step` with agents removed on 200k recorded states, all lethal/blocking bitboards for 13 steps | 0 mismatches | any mismatch |
| F1c | Opponent tracker | Compare inferred stats with `env._agents` ground truth on 500 games | estimate exact >= 99% of steps; upper bound never below truth | upper bound below truth even once: redesign the blind-pickup rule |
| F2 | Safety filter | 1000 games vs statue | 0 deaths | any death is a bug |
| F3 | Safety vs active field | 400 games each vs VerySimpleAgent, SimpleAgent, template MCTS (0.13 s), our attack-off variant | own death rate <= 3% per opponent | > 5% vs any opponent: raise k or extend the depth-2 trigger; if depth 2 does not fix it, add a pessimistic "opponent bombs at ply 2" leaf |
| F4 | Depth-2 tree | A/B on vs off at equal time, 1000 paired games vs zoo | loss rate down >= 2 points or win rate up >= 3 points, no opponent worse | otherwise drop it (simpler, faster) |
| F5 | Time | 200 full games on M4, max `act` time | M4 max <= 70 ms (= ~250 ms at 3.5x) | above: shrink the contact radius or cap depth-2 leaves |
| F6 | Memory | Full games in a linux/amd64 container, peak RSS | <= 250 MB | above: find the leak; never ship above 400 MB |
| F7 | Placement | Bootstrap 10,000 five-agent groups (one game per pairing) from the measured per-pairing outcome distributions, including held-out agents | P(1st in group) >= 0.7 and P(top 2) >= 0.9; a variant is adopted only if it raises P(1st) by >= 3 points | a change that raises mean win rate but lowers P(1st) is rejected |
| F8 | Item race | Items in the first 200 steps vs statue, ours vs VerySimpleAgent | ours >= 0.9 x VerySimpleAgent's rate (~5 per 100 steps) | below: the planner or theta is too timid; tune before adding attack |
| F9 | Anti-draw | 400 games vs our own attack-off variant (a safe, item-only opponent) | win >= 30%, loss <= 5% | if a phase change raises losses by more than it raises wins: revert it |
| F10 | Kick valuation | Kick value 1.5 vs 0.7 (Gorog's), 1000 games vs zoo | keep 1.5 if kills via moving bombs >= 10% of wins | otherwise use 0.7 |

## 6. Disagreements

### 6.1 With Codex's blind proposal (`council/codex-r1-blind.md`)

1. **Sampled regret-matching root (Search item 4).** Reject. The evidence
   favours deterministic play (Gorog OSF sec. 2.5: random tie-break "worse";
   Boney: deterministic final move better, ARX 5.3; Lanctot Tron:
   deterministic better on large boards, ADJ 6.2), and CRIT C5 already
   flags mixing as unverified in any Bomberman-like game. Placement
   argument: the template field is not adaptive, so unpredictability buys
   nothing, while sampling adds variance in a one-game format where the
   stronger agent wants less variance. At most, ADJ 6.3's "mix only where
   max-min and min-max disagree" could be tested later; it is not worth
   the interview and debugging cost up front.
2. **Opponent-policy portfolio with online weights.** Reject for now. Three
   hand-written opponent styles, a likelihood update and a beam that
   follows them cost a lot of code and testing for a gain measured nowhere
   in Pommerman (CRIT C11: prediction worked in Hypersonic, whose engine
   has no body blocking or kicks; forum postmortems say blocking risky
   moves beat prediction, ARX 2 item 6). With one game per opponent there
   is little data to fit weights. Osogami's "average over opponent
   replies" gives most of the offence benefit with no model.
3. **Selective beam search.** Not needed for the 1v1 board's goals: a
   time-indexed BFS planner over own moves reaches every item and bomb spot
   on 11x11 within the timeline horizon at a tiny cost. Build a beam only
   if F8 fails.
4. **Lean simulator "at about 24 us" as the search engine.** I would use
   `FM.step` directly for all agent transitions and write only the
   agent-free timeline, removing the largest fidelity risk Codex itself
   names ("Any mismatch blocks the design").
5. **Deadline 350 ms.** Too close at an unmeasured 3.5x factor and unknown
   harness overhead; 250 ms as a guard, with a normal operating point far
   below it (CRIT C13 also prefers 300 ms or less).
6. **Acceptance criteria.** "95% lower bound of win rate above 50%, draws
   below 10%, no matchup below 45%" is the wrong shape. Against the
   templates, games rarely reach the step cap (1.2: 0 to 9 of 100 are
   draws), so the draw criterion is vacuous there and binding only against
   safe agents; and a mean win rate above 50% says nothing about the loss
   rate that decides a one-game group. My gates are per-opponent loss
   rates (F3) and P(1st in group) (F7).
7. Agreements: no torch at play time, offline tuning only, safety first,
   rule fidelity first, joint (not sequential) root, p99 latency tests.

### 6.2 With the completeness critic

1. **"The template's 450 ms loop will regularly exceed 500 ms on the i5 ...
   an exploitable property of the field."** I doubt "regularly". The loop
   tests the clock before each rollout
   (`SA/heuristic_agent/heuristic_agent/heuristic_agent.py:29-32`), so the
   overrun is one rollout plus state conversion and `choose`. Measured this session
   (`scratchpad/tournament/overrun.py`, shipped 0.45 s budget, 60 moves vs
   SimpleAgent on the M4): median `act` 455.8 ms, max 470.8 ms. Only the
   part above 450 ms scales with CPU speed, so at 3.4x the i5 would see
   about 470 ms median and about 520 ms at the tail (UNVERIFIED
   extrapolation): occasional tail overruns, not regular ones.
   Either way, I would not design around opponents' timeouts.
2. **Section 5's three-way bake-off (A vs B vs C) as the most
   discriminating experiment.** Right question, wrong cost. Building a
   beam layer and a full depth-2 max-min layer to compare against A costs
   weeks before Round 2. My order is incremental: A is required anyway as
   the safety layer and fallback; depth-2 survivability is an increment on
   A tested by F4; C (beam) is built only if F8 shows an item deficit.
3. **"Optimise for never lose first, win second, items third"**: agreed,
   with one refinement. Items are front-loaded, not third in time: because
   any death ends the game and template games end around steps 110 to 270,
   the opening item rate is the tiebreak, so it is tuned (F8) before the
   attack layer.
4. **Finding 4 (pessimism: tune, do not avoid)**: agreed; `k` and `theta`
   are tuned, with loss rate weighted above draw rate.
5. **Draw contempt**: the critic notes no Pommerman evidence for delta
   values; I go further and keep the safety tiers phase-independent,
   putting all anti-draw pressure into attack weights and targets.
6. Agreements: 801-step episodes and own step counter, ring patrol does not
   transfer, wood-aware distance, hard deadline with margin, tournament
   simulation fitness instead of mean win rate.

## 7. Sources

Local: `AI_challenge_Manual.pdf` pp. 5, 7, 8; `AI_challenge_introduction_slides.pdf`
pp. 6, 7; `FW/forward_model.py:134-165, 590-598`; `SA/heuristic_agent/heuristic_agent/{heuristic_agent.py:29-32, game_state.py:9-15, node.py}`;
`SA/very_simple_agent/very_simple_agent/very_simple_agent.py`; `SA/groupXXX/groupXXX/groupXXX_agent.py`;
`SA/check_submission.py`; research reports `completeness-critic.md`
(findings 1, 3, 4, 5; C5, C11, C13; 2; 3.2), `local-rules-and-speed.md`
(1.2, 1.3, 1.5, 1.7, 1.8, 1.9, 1.10, 3, 5.1, 5.2, 6), `gorog-and-fsmts-code.md`
(1.1 to 1.9), `docker-agents.md` (3.4, 3.7, 3.8), `arxiv-sweep.md` (2, 3,
5.1, 5.3, 5.4), `adjacent-games.md` (1.1, 2, 3, 6.2, 6.3, 6.4),
`github-sweep.md` (JKU repos, Borealis holes), `learning-hybrid.md` (0.3,
1.4, 5); Osogami text `scratchpad/research/arxiv-sweep/txt2/osogami_1902.10870.txt:296-300, 586-602`;
Shlok README `scratchpad/research/github-sweep/Shlok/README.md`.
New measurements: `scratchpad/tournament/field.py`, `scratchpad/tournament/overrun.py`.

Web: Osogami and Takahashi, https://arxiv.org/abs/1902.10870; Görög,
https://doi.org/10.31219/osf.io/6ty43; Kowalczyk et al.,
https://arxiv.org/abs/2203.09608; Lanctot et al. Tron,
https://dke.maastrichtuniversity.nl/m.winands/documents/sm-tron-bnaic2013.pdf.

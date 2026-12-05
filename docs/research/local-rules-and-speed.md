# Local rules, upstream diff, SimpleAgent, and Python speed

Date: 2026-12-05. Scope: ground truth about the course framework in
`pommerman_students/` and what Python can afford in 500 ms on the i5-6400.

Path shorthand: `FW/` = `pommerman_students/pommerman/`. Line numbers refer to
the files as of 2026-11-24 (VERSION 0.2.0). "Verified (case N)" means the
behaviour was reproduced by a script that drives `ForwardModel.step` on a
hand-built state; scripts live in
`/private/tmp/claude-501/s/701272290349/scratchpad/research/local-rules-and-speed/scripts/`
(`verify_rules.py`, `verify_rules2.py`, `verify_env.py`, `bench_fm.py`,
`bench_repr.py`, `mem_torch.py`, `probe_simple.py`). Scratch is not durable;
copy them into `tests/` or `tools/` if we want to keep them.

## TL;DR

- Competition env: `PommeFFACompetition-v0` with 2 agents (`examples/simple_ffa_run.py:19`,
  `student_agents/check_submission.py:46`). The tournament harness itself is not in
  the repo, so "same env on the server" is UNVERIFIED but very likely.
- Game rules in `forward_model.step` are byte-for-byte upstream except one added
  counter line. The env wrapper differs: **episodes last 801 steps, not 800**,
  `obs['step_count']` lags by one, items are not seeded by `reset(seed)`.
- Opponent ammo, blast strength and can_kick are **not** in the observation;
  they must be inferred. Hidden items under wood are not observable at all.
- SimpleAgent kills itself a lot: vs a never-moving opponent it died in 25 of 60
  games (opponent never bombs, so every death is suicide); won 28, drew 7.
- Speed (M4 Pro): `ForwardModel.step` + lean copy is 14 to 24 us; a lean
  list or bitboard simulator step is about 4 us (76k to 82k steps / 300 ms);
  bitboard time-indexed escape check is 3 us vs 15 us scalar. Estimated i5-6400
  slowdown for pure Python 2.5x to 3.5x (UNVERIFIED).
- Torch: import adds about 130 MB RSS on macOS (250 MB total with pommerman).
  Mac conv latencies use Apple's AMX via Accelerate and **overstate** x86
  speed; FLOP-based i5 estimates are 0.6 to 1 ms for a 4x64 net and 5 to 9 ms
  for 8x128 at batch 1 (UNVERIFIED).

## 1. Exact rules of this course version

### 1.1 Configuration

| Item | Value | Source |
|---|---|---|
| Env id | `PommeFFACompetition-v0`, `envs.v0.Pomme`, `GameType.FFA` | `FW/configs.py:40-58` |
| Board | 11x11, 36 rigid, 36 wood, 20 items | `FW/constants.py:8-11`, `FW/configs.py:48-51` |
| Max steps | `MAX_STEPS = 800`, but episode actually lasts 801 steps (see 1.9) | `FW/constants.py:29`, `FW/envs/v0.py:340,354` |
| Observability | full (`is_partially_observable=False`, `agent_view_size=None`) | `FW/configs.py:46-56`, `FW/envs/v0.py:37` |
| Max blast strength | 10 (`agent_view_size or 10`) | `FW/envs/v0.py:328` |
| Max ammo | 10 | `FW/characters.py:56-57` |
| Start stats | ammo 1, blast_strength 2, can_kick False | `FW/characters.py:14-17,79-86`, `FW/constants.py:18` |
| Bomb fuse | created with life `DEFAULT_BOMB_LIFE + 1 = 10` | `FW/characters.py:52`, `FW/constants.py:19` |
| Flame life | created with life 2 | `FW/characters.py:170` |
| Actions | 0 Stop, 1 Up, 2 Down, 3 Left, 4 Right, 5 Bomb | `FW/constants.py:118-125` |

Rows are the first index: Up = row-1, Down = row+1 (`FW/utility.py:357-370`).

### 1.2 Board generation

- 2-agent layout: Agent0 always at (1,1), Agent1 always at (9,9)
  (`FW/utility.py:94-97`; `FW/envs/v0.py:308-313` reads them back). Who gets
  seat 0 in the tournament is UNVERIFIED.
- Walls are placed in mirrored pairs (x,y) and (y,x) (`FW/utility.py:64-75`),
  and diagonal cells x==y are excluded from wall placement
  (`FW/utility.py:84-87`). So the **main diagonal is always free and the board
  is symmetric under transpose**. Both spawns lie on that diagonal, so the board
  is **not** symmetric between the two players: each seat gets a different
  neighbourhood. Measured over 3000 boards: 3000/3000 transpose-symmetric,
  0/3000 symmetric under 180 degree rotation with agent swap, diagonal free
  3000/3000 (`verify_env.py`).
- Breathing room: (1,2), (1,3), (2,1), (3,1), (9,8), (9,7), (8,9), (7,9) are
  always passage (`FW/utility.py:110-114`). The 4-agent guaranteed wood lanes are
  not laid for 2 agents (`FW/utility.py:123-134`).
- Rejection sampling: regenerate while more than 4 passages are unreachable from
  the last agent treating wood as walkable (`FW/utility.py:153-154,178-204`).
  Consequence: the agents are always connected through passage plus wood
  (3000/3000), but connected through passage alone in only 3/3000 boards. You
  must blow wood to reach the opponent.
- Exact counts every game: 36 rigid, 36 wood, 20 items (3000/3000).
- Items: 20 distinct wood cells chosen uniformly, type uniform over
  {ExtraBomb 6, IncrRange 7, Kick 8} (`FW/utility.py:159-175`). So
  P(item | wood) = 20/36 = 0.56. Measured types over 60k items: 20131 / 20127 /
  19742.
- Walls use the env's `np.random.default_rng` (`FW/envs/v0.py:67,230-232`,
  `FW/utility.py:66-67`); items use the global stdlib `random`
  (`FW/utility.py:163-172`). `reset(seed=s)` reproduces the walls but not the
  items; you also need `random.seed`. Verified in `verify_env.py`.

### 1.3 Step order inside `ForwardModel.step` (`FW/forward_model.py:133-495`)

1. **Flames tick** (`:143-158`). A flame with life 0 is removed; its cell
   becomes the hidden item from `items` (and the item is deleted from the dict)
   or Passage. Other flames tick life -1. All surviving flames are redrawn
   (`:164-165`).
2. **Agent intents** (`:178-198`). Every alive agent's cell is set to Passage.
   Stop does nothing. Bomb: if no bomb is on the agent's cell and ammo > 0,
   ammo -= 1 and a bomb with life 10 and the agent's current blast_strength is
   added (`:190-195`, `FW/characters.py:49-54`). Bomb while standing on a bomb is
   a no-op and does not consume ammo (verified case 36). Moves: desired cell is
   the neighbour if on-board and not Rigid/Wood (`FW/utility.py:207-234`). Bombs,
   flames, items and other agents are all "valid" here; collisions are resolved
   later. Off-board or into wall = stay (case 35).
3. **Bomb intents** (`:201-211`). Moving bombs want the next cell if on board,
   not a powerup, not a wall. Otherwise they stay.
4. **Crossings** (`:213-254`). Agent/agent swap: both revert (case 2).
   Bomb/bomb swap: both revert. Agent/bomb head-on: only the bomb reverts.
5. **Same-target conflicts** (`:256-289`). Iterated to a fixed point: an agent
   reverts if 2+ agents or 2+ bombs want its target; a bomb reverts under the
   same condition. Reverting adds occupancy at the original cell, so chains
   propagate. A single agent and a single bomb wanting the same cell are left
   to step 6.
6. **Kicks and agent/bomb contact** (`:291-416`). For each bomb whose target is
   also an agent's target: if the agent did not move, the bomb reverts and
   stops (`:317-323`). If the agent moved and cannot kick, both revert
   (`:327-333`). If it can kick and the cell beyond (in the agent's move
   direction) is on board, has no agent or bomb target, is not a powerup and
   not a wall, the bomb is moved there **in this same step** and gets
   `moving_direction` = agent's direction; the agent takes the bomb's old cell
   (`:335-352`). Otherwise both revert. A second fixed-point loop undoes kicks
   that later collide (`:368-416`).
7. **Commit** (`:418-436`). Bombs not kicked whose desired cell equals their
   current cell are stopped (moving_direction None). Agents move; landing on a
   powerup applies it and increments `picked_up_items` (`:432-436`).
8. **Bomb tick and explosions** (`:438-475`). Every bomb life -1. A bomb
   explodes if life hits 0 **or** if its cell currently shows Flames
   (`:442-448`). Exploding bombs return ammo to their owner immediately
   (`:459`), then paint the blast into `exploded_map`. Any remaining bomb inside
   the map is set to explode; loop until no new explosions (chain, `:451-475`).
9. **Board refresh** (`:477-486`). Bombs drawn, new flames (life 2) appended
   for every blast cell, all flames drawn.
10. **Deaths** (`:488-493`). Any alive agent whose cell is Flames dies;
    otherwise the agent value is drawn. Death is checked only here, at the end
    of the step, on the agent's post-move cell.

### 1.4 Simultaneous move conflicts (all verified)

| Situation | Result | Case |
|---|---|---|
| Both agents step into the same empty cell | both stay | 1 |
| Agents swap cells | both stay | 2 |
| A steps into B's cell while B steps away | both move (following is legal) | 3 |
| A steps into B's cell, B stays or lays a bomb | A stays | 4, 5 |
| A steps into B's cell, B is blocked (wood / bomb) | both stay (chain bounce) | 33, 34 |
| Agent without kick steps into a bomb | agent stays | 6, 23 |
| Agent follows a moving bomb into its vacated cell | allowed | 25 |
| Agent and moving bomb target the same cell (no kick) | both stay, bomb stops | 17 |
| Agent and moving bomb head-on (no kick) | agent stays, bomb stops | 26 |
| Same, agent can kick | agent moves in, bomb kicked back | 26b |
| Both agents with kick kick the same bomb from opposite sides | nothing moves | 24 |
| Kick target cell entered by the opponent in the same step | kick fails, kicker and bomb stay | 27 |

### 1.5 Bombs, kicking, moving bombs

- Kicked bomb moves one cell in the kick step itself, then 1 cell per step,
  keeps its fuse ticking (cases 7, 22).
- A moving bomb stops when its next cell is a wall, a powerup, off-board
  (`:208-211`), another bomb (case 28), a cell targeted by another bomb
  (case 29), or a cell where an agent stands or arrives (cases 8, 17). It stops
  **adjacent** to a standing agent (case 8).
- A moving or kicked bomb that enters a Flames cell explodes that same step
  (`:446-448`; cases 11, 18). Kicking a bomb into a live flame is an instant
  detonation one cell beyond the bomb (case 11 killed the kicker, whose blast
  range covered its own new cell).
- Kick is impossible onto a powerup or wall or into an agent (cases 9, 10).
- No bomb ownership on the board; the `Bomb.bomber` back-reference only
  matters for returning ammo (`FW/characters.py:116`, `FW/forward_model.py:459`).

### 1.6 Blast geometry

- `Bomb.explode` (`FW/characters.py:140-148`): up/left/right use
  `range(1, blast_strength)`, down uses `range(blast_strength)` (includes the
  centre). Net effect: centre plus **blast_strength - 1 cells in each
  direction**. bs=2 is a plus of radius 1, bs=3 radius 2 (case 12).
- Per ray (`FW/forward_model.py:461-469`): off-board stops; Rigid stops and is
  not burned; Wood is burned and stops the ray. Agents, bombs, powerups and
  existing flames do **not** stop the ray (case 13).
- Exposed powerups in the blast are destroyed (cell becomes passage after the
  flame) (case 13, cell (7,5)).
- Chain: any bomb whose cell is in the blast explodes in the same step,
  regardless of its remaining fuse; its own blast is then added (case 15).
  Ammo returns to both owners in that step.

### 1.7 Timing

Let L = `obs['bomb_life']` at a bomb (equals internal life after this step's
tick; a freshly laid bomb shows 9). The bomb explodes at the end of the L-th
future step (case 14: laid in step 1, exploded in step 10). Its blast cells are
lethal at the end of future steps L, L+1, L+2 and safe to enter in step L+3.

Flames: internal life 2 -> 1 -> 0 -> removed (`FW/forward_model.py:146-157`).
The observation reports `flame_life = life + 1`, i.e. 3, 2, 1
(`FW/forward_model.py:533-536`). A cell showing flame_life 1 is cleared at the
start of the next step and is **safe to enter now**; flame_life 2 or 3 kills
(case 16). An agent leaving a blast cell in the explosion step survives
(death uses post-move position).

### 1.8 Items and hidden information

- Board shows Wood over hidden items; nothing in the observation reveals them
  (`verify_env.py`: board 2, all other maps 0 at an item cell).
- An item appears only when the flame on the former wood cell expires
  (`FW/forward_model.py:148-154`). During the 3 flame observations the item is
  still hidden.
- An agent that steps into a flame_life 1 cell on former wood picks up the
  revealed item in the same step; the other player never sees which item it was
  (case 20). This is the only unobservable pickup.
- Double blast: if a second explosion hits a former-wood cell while its first
  flame is alive, the item is revealed and immediately painted over by the
  newer flame, then lost (case 21). Blasts therefore destroy both exposed and
  about-to-appear items.

### 1.9 Termination and rewards

- `get_done` for FFA: done when 1 or 0 agents are alive, or `step_count >=
  max_steps` (`FW/forward_model.py:590-598`).
- `_step_count` is incremented **after** `_get_done` and after building the
  observation (`FW/envs/v0.py:340-354`). Measured: Stop/Stop lasts **801**
  env steps; `obs['step_count']` is 0 after reset and still 0 after step 1, k-1
  after step k (`verify_env.py`). Upstream increments first (upstream
  `envs/v0.py:200-202`), giving 800.
- Rewards for FFA with 2 agents: single survivor +1 / -1; timeout returns
  `[-1]*4` (a length-4 list); simultaneous death: info `Tie`
  (`FW/forward_model.py:654-663,609-617`; case 19). Course scoring: point only
  if the opponent dies; draw 0; tiebreak = items collected (manual section 4,
  `AI_challenge_Manual.pdf` p. 7-8), which the env counts in `picked_up_items`
  (`FW/forward_model.py:436`).

### 1.10 Observation contents (`FW/forward_model.py:497-587`, `FW/envs/v0.py:256-278`)

`env.step` / `reset` return a tuple with one dict per agent:

| Key | Type | Notes |
|---|---|---|
| board | uint8 11x11 | agents drawn on top of their own bomb; bombs hidden under agents |
| bomb_blast_strength | float64 11x11 | per bomb, owner not given |
| bomb_life | float64 11x11 | see 1.7 |
| bomb_moving_direction | float64 11x11 | 1..4 or 0 |
| flame_life | float64 11x11 | 3/2/1, see 1.7 |
| position | tuple | own |
| ammo, blast_strength, can_kick | int, int, bool | **own only** |
| alive | tuple of agent ids (10, 11) | |
| enemies | (11, 12, 13) for seat 0 | includes non-existent Agent2/3 (`FW/characters.py:25-31`) |
| teammate | 9 (AgentDummy) | |
| step_count | int | lags by 1 (1.9) |
| game_type | 1 | |
| game_env | `'builtins:str'` | harmless bug (`FW/forward_model.py:577-580`) |

Opponent ammo, blast_strength and can_kick are **not observable**
(`attrs` at `FW/forward_model.py:547-550` are read from the observing agent).
They must be tracked: start 1/2/False; +1 ammo per bomb explosion of their
bombs (including chains); -1 per bomb laid (a new bomb with life 9 under their
position is theirs); pickups are visible when they step onto a powerup that was
on the previous board, except the case-20 blind pickup. Their current blast
strength is revealed exactly by `bomb_blast_strength` whenever they lay a bomb;
kick is revealed by their first kick.

Practical gotcha: `check_submission.py:47-49` passes `env.reset()[0]`, which is
the **tuple of both observations**, to `act`. SimpleAgent survives this only
because of `if isinstance(obs, tuple): obs = obs[0]`
(`FW/agents/simple_agent.py:31-32`). Our agent needs the same guard or the
submission check fails. `Pomme._validate_actions` raises `ValueError` for any
action that is not an `int`/`np.integer` in 0..5 (`FW/envs/v0.py:112-124`), so
`act` must return a plain int.

## 2. Upstream diff (MultiAgentLearning/playground @ 5315f6d, 2023-12-19)

Command: `diff -r` of the shallow clone's `pommerman/` against `FW/`.
`forward_model.step` mechanics are identical. Behavioural differences:

1. **Episode length 801 vs 800 and step_count lag** (`FW/envs/v0.py:340-354` vs
   upstream `:200-202`).
2. **RNG split**: walls from `np.random.default_rng` (seedable by
   `reset(seed)`), items from global `random` (`FW/utility.py:66-69,163-172`;
   upstream uses `random.sample` on a set at `utility.py:66`, which fails on
   Python 3.11+). Same seed gives different boards than upstream.
3. **Observation format** (`FW/envs/v0.py:256-278`): tuple instead of list;
   `enemies`/`teammate` are ints instead of `Item` enums (unless
   `backward_compatibility=True`, which the competition config sets False at
   `FW/configs.py:55`); `alive` is a tuple; `game_env` is a string.
4. **Gymnasium API**: `reset` returns `(obs, {})`, `step` returns 5 values;
   env wrapped in `OrderEnforcing` (`FW/__init__.py:36-66`).
5. **Strict action validation** (`FW/envs/v0.py:112-124`).
6. **picked_up_items counter** added (`FW/characters.py:19,86`,
   `FW/forward_model.py:436`).
7. `ForwardModel.act` looks up an agent's observation by list index instead of
   `agent_id` (`FW/forward_model.py:106,115`); matters only with a training
   agent.
8. Non-behavioural: Docker/HTTP/TensorForce agents and `network` removed;
   `DummyAgent` (always Stop) added (`FW/agents/dummy_agent.py`);
   `POSSIBLE_ACTIONS` constant; render API trimmed; unicorn-style sprites;
   `helpers` uses importlib instead of `eval`.

`build/lib/pommerman` is identical to `FW/` apart from a README; the conda
env imports `FW/` (checked `pommerman.__file__`).

## 3. SimpleAgent (`FW/agents/simple_agent.py`)

Decision list per step (`:30-115`), using a BFS ("_djikstra", depth 10) that
treats Rigid, Flames and Fog as excluded and enemies and bombs as impassable
(`:117-182`, `FW/utility.py:303-311`):

1. If in line with a bomb within BFS distance <= its blast_strength, flee:
   pick a random direction not toward a threatening bomb; if all four are
   threatened (standing on a bomb), pick the first direction that leads off the
   bomb's row and column within range (`:54-60,184-320`).
2. If the enemy is at BFS distance 1 and bombing is "safe", lay a bomb
   (`:62-65`).
3. Move toward an enemy within 3 steps; if this repeats the previous direction
   it only does so 50% of the time (`:67-72`).
4. Move toward a powerup within 2 steps (`:74-77`).
5. If wood is adjacent: bomb if "safe", else Stop (`:79-84`).
6. Move toward wood within 2 steps if that step is not in any bomb's line
   (`:86-92`).
7. Random valid, non-threatened, not recently visited direction, preferring to
   move (`:94-115`).

Measured: `act` takes 0.58 ms mean, 1.0 ms max on M4 Pro (`probe_simple.py`),
so it is usable as an opponent model in shallow rollouts but not in thousands.

Weaknesses (code-derived unless marked measured):

- **Suicidal**: measured vs a DummyAgent that never moves or bombs, SimpleAgent
  won 28, **died 25**, drew 7 of 60 games. Every death is self-inflicted.
- **Ignores `bomb_life`, `flame_life` and `bomb_moving_direction`
  entirely** (only `bomb_blast_strength` is read, `:47`). It treats a bomb with
  life 9 and life 1 the same, cannot plan around chain timing, and does not see
  kicked bombs coming.
- Danger is "same row/column and BFS distance <= blast_strength" (`:194-196`),
  ignoring walls between and the true radius (strength - 1). The escape step
  only avoids directions pointing at a bomb; stepping sideways can put it in
  line with another bomb (`:291-320`). Two bombs in a cross pattern defeat it.
- `_maybe_bomb` (`:335-360`) asks only whether some passage is reachable
  that is off-axis or farther than blast_strength, on the current board. It
  ignores the enemy moving into that escape route, other bombs' timers and its
  own existing bombs. Body-blocking its escape cell kills it.
- It treats enemies as walls in BFS. A bomb whose only path runs through the
  enemy's cell gets distance inf and is ignored (`:190-196`) although blasts
  pass through agents.
- Attack logic is only "bomb when adjacent". It never sets up traps, never
  kicks intentionally (bombs are impassable to its BFS and filters), never
  values Kick. Powerups are taken only within 2 steps.
- Approach toward an enemy within 3 steps is deterministic except for the 50%
  repeat rule, so it can be lured into corridors and dead ends.
- `_djikstra` scans `range(max(0, x - depth), min(len, x + depth))`, which drops
  row/col x+10 (`:138-139`); harmless on 11x11 except from row/col 0.
- Many ties: SimpleAgent vs SimpleAgent ended 5/40 draws in earlier runs
  (`docs/plans/agent-research.md`), 7/60 here vs a static opponent.

## 4. Exploitable mechanics

1. **Body blocking.** Simultaneous-move rules (1.4) mean a stationary agent is
   a wall, and contesting the same target cell bounces both. In a corridor you
   can deny the opponent's only escape cell while their own or your bomb ticks.
   SimpleAgent's escape and `_maybe_bomb` ignore this.
2. **Corridor and dead-end traps.** Agents only connect through wood (1.2),
   so the map is full of corridors. A bomb whose blast covers every cell the
   opponent can reach before it explodes is a forced kill; compute with the
   time-indexed reachability in 5.3.
3. **Kick tricks.** A kicked bomb rolls into the opponent and stops adjacent,
   so with bs >= 2 they are in the blast unless they leave the line. A bomb
   kicked into live flames detonates instantly (no reaction time). The opponent
   can cancel a kick by stepping into the target cell (case 27), and our own
   kick into flames can kill us (case 11).
4. **Chain-shortened fuses.** Detonating any bomb near an opponent bomb
   makes it explode now (1.6). Opponents that read `bomb_life` literally (the
   template `game_state.py`, SimpleAgent) can be caught by a chain.
5. **Flame timing.** flame_life 1 cells are free to enter; leaving a blast on
   the explosion step is enough. Precise timing lets us pass through
   blast zones that naive agents avoid, and pick up items from flame_life 1
   cells unseen by the opponent (case 20).
6. **Item denial.** Blasts destroy exposed items and items still under a
   flame (cases 13, 21). Tiebreak is items collected, so denial matters.
7. **Own bomb as a wall.** A bomb blocks non-kicking agents (case 6), so
   laying a bomb in a corridor seals it for 9 steps.
8. **Asymmetric seats.** Each seat sees a different board (1.2); evaluate both
   seats when testing.
9. **Draw = 0 and 801 steps.** Late-game aggression costs nothing relative to a
   draw unless it risks death.

## 5. Speed benchmarks (Apple M4 Pro, Python 3.12.16, numpy 1.26.4)

### 5.1 Framework forward model (`bench_fm.py`)

States recorded from 20 SimpleAgent vs SimpleAgent games (6069 states; mean
0.66 bombs, max 4 bombs, max 19 flames). "Busy" = top 100 by bombs + flames/5
(mean 2.3 bombs, 7.5 flames).

| Op (us) | median states | busiest 100 |
|---|---|---|
| lean copy (`board.copy()` + `__dict__` copies) | 0.76 | 1.89 |
| `copy.deepcopy` | 17.8 | 55.4 |
| pickle dumps + loads | 18.2 | 37.6 |
| lean copy + `ForwardModel.step` | 14.3 | 24.0 |
| deepcopy + `ForwardModel.step` | 33.0 | 81.1 |
| step inside a 10-step rollout (random actions) | 16.5 | 19.7 |

Implied on M4 Pro: about 12.5k to 21k `FM.step` per 300 ms; on the i5 about
4k to 7k (UNVERIFIED, factor in 5.4). Most of the per-step cost is fixed
overhead (`np.zeros_like`, `np.where`, dicts, enum lookups), not bombs.

### 5.2 Lean representations (`bench_repr.py`)

Same algorithms on a 13x13 padded flat grid (border = rigid, neighbours at
+-1, +-13) for list, bytearray and numpy 1-D storage; an idiomatic Python-int
bitboard version (169-bit masks, flood fill by shifts); vectorised numpy for
BFS. Test state: real mid-game board, 6 bombs (one exploding now and chaining
into a second), 4 flames. Simplified rules (no kick); scalar and bitboard
results were cross-checked for identical flames, danger maps and escape counts.
Best of 5 runs, us per op:

| Op | list | bytearray | numpy scalar | int bitboard | numpy vectorised |
|---|---|---|---|---|---|
| copy state | 0.66 | 0.20 | 0.37 | 0.04 | 0.12 |
| copy + apply 2 moves | 0.95 | 0.69 | 4.51 | 0.63 | n/a |
| copy + tick (chain explosion) | 3.35 | 3.71 | 24.4 | 2.78 | n/a |
| copy + moves + tick (1 step) | 3.94 | 4.23 | 29.9 | 3.67 | n/a |
| BFS depth 10 | 2.19 | 2.25 | 38.1 | 2.00 | 35.7 |
| danger map, 6 bombs, chain-aware | 5.84 | 6.60 | 40.9 | 6.33 | n/a |
| time-indexed escape, 13 ticks | 14.9 | 16.3 | 324 | **2.99** | 57.1 |

Steps per 300 ms on M4 Pro: list 76k, bytearray 71k, bitboard 82k, numpy
scalar 10k. Estimated i5-6400: roughly 22k to 33k for list/bitboard
(UNVERIFIED).

Conclusions:

- Never index numpy element-wise in the hot loop (7 to 20x slower than a list).
  Vectorised numpy is also slower than plain Python at this board size because
  each call costs about 1 us of overhead.
- Lists and bitboards are on par for stepping. The scalar tick spends about 2
  us scanning all cells for flames; keeping an explicit flame list would close
  most of that gap.
- **Bitboards win the safety check by 5x** (escape over 13 ticks in 3 us).
  A hybrid (grid or bitboard for stepping, bitboards for danger/escape) is the
  obvious design. Full rules (kick, moving bombs) will add cost; a guess is
  +30% to +60% per step (UNVERIFIED until the real simulator exists).
- Lean simulator vs framework: about 4 us vs 14 to 24 us per step, so a 4 to
  6x gain plus near-free copies.

### 5.3 What a node costs

If a search node = copy + joint step + bitboard escape check for both agents
(about 4 + 2x3 = 10 us on M4 Pro), budgeting 300 ms gives about 30k nodes on
M4 Pro and about 9k to 12k on the i5 (UNVERIFIED). Shallow joint-action
max-min (36 joint actions per ply) can therefore afford depth 2 fully (1.3k
nodes) and depth 3 only with pruning (46k).

### 5.4 i5-6400 slowdown estimate (UNVERIFIED)

- i5-6400: 4 cores, 4 threads, 2.7 GHz base, 3.3 GHz max turbo, AVX2, 6 MB
  cache ([Intel ARK](https://www.intel.com/content/www/us/en/products/sku/88185/intel-core-i56400-processor-6m-cache-up-to-3-30-ghz/specifications.html)).
- PassMark single-thread rating: i5-6400 about 1947
  ([cpubenchmark id 2578](https://www.cpubenchmark.net/cpu.php?id=2578)); M4 Pro
  about 4550 ([cpubenchmark compare](https://www.cpubenchmark.net/compare/4584vs4580vs6346vs6345/Apple-M1-Pro-8-3200-MHz-vs-Apple-M1-Pro-10-3200-MHz-vs-Apple-M4-Pro-12--vs-Apple-M4-Pro-14-)).
  Ratio 2.3x. Values taken from search snippets of these pages, not re-read.
- CPython interpreter loops are branchy and cache-sensitive, where Apple's
  wide cores tend to beat synthetic averages, so I estimate **2.5x to 3.5x**
  for our pure-Python code, planning number 3x. Python version on the server is
  unknown (local env is 3.12; 3.11+ is much faster than 3.8 to 3.10, so a
  different interpreter would shift this). Only a run on real Skylake hardware
  settles it; any Skylake-era Linux box or a cloud VM pinned to an old Xeon is a
  reasonable proxy.

## 6. Memory and torch (`mem_torch.py`)

RSS measured with `ps -o rss` in fresh processes on macOS:

| Stage | RSS |
|---|---|
| python + numpy | 33 MB |
| + `import pommerman` | 119 MB |
| + env, 200 SimpleAgent steps | 120 MB |
| + `import torch` | 250 MB (torch import 0.4 to 0.5 s) |
| + 8x128 net, 20 forwards at batch 64 | 315 MB |

`import pommerman` pulls in pyglet's Cocoa window backend via
`pommerman.graphics` (about 80 MB on macOS; `-X importtime` shows
`pyglet.window` dominating). On a headless Linux box this number differs
(UNVERIFIED). Whether the 500 MB limit applies to our process alone or to a
process shared with the opponent is UNVERIFIED: the framework runs both
agents' `act` in one process (`FW/forward_model.py:89-131`, `FW/envs/v0.py:237-245`).
If the server does the same, the opponent's imports and torch threads count
against the same process, and `torch.set_num_threads` is process-global, so
the opponent can change it.

Latency, input 18x11x11, conv3x3 + ReLU stack plus small policy/value heads,
`torch.inference_mode`, median ms (p95 similar):

| Net | params | 1 thread b1 | b8 | b64 | 4 threads b1 | b8 | default (10) b1 | b8 |
|---|---|---|---|---|---|---|---|---|
| 4x64 | 131k | 0.24 | 1.75 | 15.5 | 0.17 | 0.83 | 0.16 | 0.68 |
| 6x64 | 205k | 0.39 | 2.74 | 22.4 | 0.25 | 1.30 | 0.25 | 1.14 |
| 8x64 | 278k | 0.54 | 3.60 | 29.5 | 0.31 | 1.65 | 0.31 | 1.38 |
| 8x128 | 1064k | 0.99 | 8.46 | 90.8 | 0.75 | 3.38 | 0.71 | 2.61 |

`torch.jit.trace` + `freeze` gave no gain (6x64 b1: 0.411 vs 0.414 ms).

Caveat, important: this macOS torch build uses Accelerate for BLAS
(`torch.__config__.show()`: `BLAS_INFO=accelerate`, `USE_MKLDNN=OFF`), which
runs on Apple's matrix coprocessor. 8x128 at batch 1 is 255 MFLOP, so 0.99 ms
means about 257 GFLOP/s on "one thread", more than a single NEON core can do.
These numbers do **not** transfer to x86. FLOP-based estimate for the i5
(AVX2 FMA, 3.3 GHz, 2 FMA units, peak about 106 GFLOP/s per core; assume 30%
to 50% efficiency for tiny 11x11 convs in oneDNN): per-sample cost 4x64
(29 MFLOP) 0.6 to 1.0 ms, 6x64 (47 MFLOP) 0.9 to 1.6 ms, 8x64 (65 MFLOP) 1.3 to
2.2 ms, 8x128 (255 MFLOP) 5 to 9 ms, all at 1 thread (UNVERIFIED). Batching
helps more on x86 than here.

Thread oversubscription: torch defaults to one intra-op thread per physical
core (10 here, 4 on the i5). On a 4-core box shared with the opponent, the
OS, and possibly parallel games, a multithreaded forward can stall on a
descheduled worker and blow the 500 ms budget. Multithreading only helped at
batch >= 8 here. Recommendation: call `torch.set_num_threads(1)` (and set
`OMP_NUM_THREADS=1` before importing torch if we control the environment)
and batch leaf evaluations instead.

## 7. Open questions for the tutors

- Is the tournament env exactly `PommeFFACompetition-v0` from this package,
  with its 801-step quirk? Which seat do we get, and are both seats played per
  pairing?
- Is memory measured per agent process or for a shared process with the
  opponent? Does the harness import pommerman (and pyglet) in our process?
- How is the 500 ms measured (wall clock around `act`)? Is constructor time
  limited?
- Python version and OS on the i5 machine.

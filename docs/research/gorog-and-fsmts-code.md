# Source analysis: Gorog (frankfurt 2019, eisenach 2018), Agent47Agent, pomcpp / pomcpp2 vs course forward model

Status: 2026-12-05. Code read only, nothing built or executed. Every claim cites
`repo@commit path:line`. Things not checked against running code are marked
UNVERIFIED.

## 0. Sources and versions

| Repo | Commit | Notes |
|---|---|---|
| https://github.com/gorogm/pommerman_cpp | `33253a8` (2020-07-26, master) | frankfurt = NeurIPS 2019 winner. MIT. |
| same repo, commit `59cdce9` (= `33253a8^`, 2019-11-08) | | Last commit before "code cleaned"; contains `eisenach_agent.cpp`, last edited `0270f7d` 2018-11-22 |
| https://github.com/gorogm/pommerman_python | `97de305` | Python playground fork with the ctypes wrapper. Apache-2.0 |
| https://github.com/YichenGong/Agent47Agent | `00bdc1b` (2018-07-01) | Apache-2.0 (inherited playground license) |
| https://github.com/dist1ll/pomcpp | `1d209ea` | MIT, original C++ engine Gorog forked |
| https://github.com/jw3il/pomcpp2 | `704197c` (2023-02-22) | MIT, fork with Python-consistency fixes |
| Course framework | `pommerman_students@070334a` | `pommerman/forward_model.py`, `characters.py`, `constants.py`, `utility.py` |

Placements: Wikipedia lists Agent47Agent (Yichen Gong) 1st and Görög's "aiKiller" 2nd
in the 2018 FFA warm-up, Görög "eisenach" 2nd at NeurIPS 2018 (team), Görög 1st at
NeurIPS 2019 (team radio) (https://en.wikipedia.org/wiki/Pommerman_Challenge). No
write-up by Görög was found; his README asks to "cite the corresponding report from
arxiv" without a link (`pommerman_cpp@33253a8 README.md`, last line). UNVERIFIED that
such a report exists.

Provenance check: master `frankfurt_agent.cpp` equals the competition version minus
`#ifdef` debug blocks. `git diff 33253a8^ 33253a8 -- src/agents/frankfurt_agent.cpp`
only removes `GM_DEBUGMODE_*`, `RANDOM_TIEBREAK`, `SCENE_HASH_MEMORY`,
`DISPLAY_*` blocks (all disabled in the build) and adds one comment. Last functional
commits: "time limit: 100 -> 150 ms" (`21ca77c`, 2019-11-08), "prefer chained bombs"
(`5580b99`). `gottingen_agent.cpp` is frankfurt plus debug output (diff is only
debug code and the disabled hash/tiebreak blocks).

## 1. Frankfurt (NeurIPS 2019 winner): implementable specification

File: `pommerman_cpp@33253a8 src/agents/frankfurt_agent.cpp` (below: `F:<line>`),
constants in `include/agents.hpp:145-154` (`H:<line>`).

### 1.1 Build, threading, time control

- Compiled with `-Ofast -march=native -ffast-math`, OpenMP, and
  `add_definitions(-DTIME_LIMIT_ON)` (`CMakeLists.txt`).
- Root parallelism only: `#pragma omp parallel for ... num_threads(depth < 1 ? 6 : 1)`
  over the 6 own moves (`F:246-250`). Each root move gets its own thread, deeper
  levels are serial. `moves_in_chain` / `positions_in_chain` are `threadprivate`
  (`H:120-124`).
- Clock starts at the C entry point before state conversion
  (`src/bboard/bboard.cpp:740`).
- No iterative deepening. Fixed-depth DFS; before recursing it checks elapsed
  ms and, if over budget, replaces the subtree by the leaf evaluation
  (`F:386-393`): recurse iff `millis < 130 || (depth < 3 && millis < 140) ||
  (depth < 2 && millis < 145)`, else `runAlreadyPlantedBombs`. Prints `OVERTIME`
  above 147 ms. Because the root is parallel, truncation hits all 6 root moves
  equally. A serial port of this scheme would starve the later root moves: do
  not copy it into single-threaded Python.

### 1.2 Per-turn preprocessing (`act`, `F:496-672`)

1. `createDeadEndMap(state)` (`F:497`, `F:453-494`), see 1.6.
2. Visible-agent counts (`F:509-522`). `lastSeenEnemy = timeStep` when an enemy is seen.
3. Branching budgets (`F:524-552`), per other agent with Manhattan distance `dist`:
   - teammate: `+1 if dist<3`, `+1 if dist<10`; if teammate starts on a bomb, `max(2, .)`.
   - enemy i: `+1 if dist<3`, `+1 if dist<3 && seenAgents==1`, `+1 if dist<10`;
     `max(2, .)` if the enemy starts on a bomb (`starts_on_bomb`, set by the bridge
     when a bomb is under the agent, `environment.cpp:318-339`).
   - `iteratedAgents` = number of agents with budget > 0.
   - `myMaxDepth = 6 - iteratedAgents` (`F:552`).
   So an agent is branched at search depth `d` iff `d < budget`; otherwise it is
   simulated as IDLE.
4. `rushing = timeStep < 75 && both enemies alive && seenAgents < 2` (`F:554`).
5. Anti-oscillation detector (`F:556-578`): keeps the last 12 positions of all 4
   agents; `sameAs6_12_turns_ago` is true iff every agent is now at the same
   position as 6 and 12 turns ago.
6. Blocked-move detector (`F:580-598`): if our position differs from the
   expected position after last turn's move, `lastMoveWasBlocked = true`,
   `lastBlockedMove = last move`.
7. `goingAround = timeStep > 75 && timeStep - lastSeenEnemy > 2` (`F:600`).
8. `runOneStep(state, 0)`; the chosen move is `depth_0_Move` (`F:602-604`).
9. Radio messages (`F:618-666`), team-only.

### 1.3 Search (`runOneStep`, `F:238-451`)

Nested loops per ply: own move (0..5), teammate move (5..0), enemy1 move (5..0),
enemy2 move (5..0). One simulated `Step` per joint action. Pseudocode in 1v1 form
is in 1.9.

Move generation and pruning:
- Own move (`F:254-263`): skip BOMB if no ammo (`maxBombCount - bombCount <= 0`)
  or a bomb is already under us; skip a direction unless the target is in bounds
  and is passage, power-up or an agent, or is a bomb and we can kick (`_CheckPos2`,
  `F:25-27`). Moving into flames or a non-kickable bomb is never generated.
  IDLE is always generated.
- Other agents (`F:273-296`, `F:304-329`, `F:336-361`): non-IDLE moves only if
  `depth < budget`, agent alive and visible, same validity rules with that agent's
  `canKick`/ammo.
- Enemy depth-2 restriction (`F:321-322`, `F:353-354`): for `depth > 1`, a non-IDLE
  enemy move is generated only if the enemy placed a bomb at ply `depth-2` or
  `depth-1`, or the move itself is BOMB ("No long simulations if no
  step-bomb-step cycle"). With budget at most 3 this only affects depth 2.
- IDLE dedupe (`F:290-295`, `F:324-329`, `F:356-361`): an agent's IDLE is skipped
  if some result already exists and the agent stands on our desired cell.
- Swaps dropped (`F:369-373`): `Step` returns false when any two agents try to
  swap cells (`step.cpp:26-28`, `step_utility.cpp:160-189`); that joint action
  is not evaluated at all.
- Disabled: transposition hash `SCENE_HASH_MEMORY` ("8-10x less simsteps, but 40%
  less wins", `F:237`), random tiebreak (`F:236`), opposite-move pruning
  ("Slower and worse", `F:264-266`).

Backup (`F:401-425`):
- For each own move m and teammate move t: `minE = min over (e1,e2)` of child
  values (values `<= -100` ignored), `avgE = mean over all (e1,e2)` children.
- Intended: `value(m, t) = minE + 0.1 * avgE` (`weight_of_average_Epoint = 0.1f`,
  `H:154`), `value(m) = max over t`. As coded (`F:418-425`), inside the teammate
  loop the running maximum is updated first and then `0.1 * avgE` of the current
  teammate move is added to the running maximum, so in 2v2 the bonuses of all
  evaluated teammate moves accumulate. In 1v1 only t = IDLE exists, so exactly
  `value(m) = min_E v + 0.1 * mean_E v`.
- Invalid own moves stay at -10000.
- Node value = max over own moves, ties to the lowest index (strict `>`,
  `F:440-445`), order IDLE, UP, DOWN, LEFT, RIGHT, BOMB.

### 1.4 Leaf (`runAlreadyPlantedBombs`, `F:223-234`)

- Up to `BOMB_LIFETIME = 10` iterations of `TickAndMoveBombs`
  (`include/step_utility.hpp:88-120`): every bomb timer -1, explode at 0 (with
  chain reactions via flame spawning), moving bombs advance one cell if the target
  is passage or flame (`_CheckPos_any`, `bboard.cpp:144-147`), explode if they
  enter a flame, otherwise stop.
- Agents do not move. Flames are not ticked. So any agent standing in a blast
  line at the horizon dies in the leaf. This is the whole "can I survive" test:
  within the 5-6 search plies the agent must reach a cell outside all blasts.
- Early stop when the game is decided: `aliveAgents < 2 ||
  (aliveAgents == 2 && agents[0].dead == agents[2].dead)` (team test).
- `relTimeStep++` per tick, used by the time discounting. Then `scoreState`.

### 1.5 Evaluation (`scoreState`, `F:49-221`), every term

Notation: `t_d = diedAt - timeStep` (plies from now to death), `rel = relTimeStep`
at evaluation, `r = 0.98` (`H:146`), `laterBetter(x<0, t) = x * r^t`,
`soonerBetter(x>0, t) = x * r^t` (`F:29-47`; powers precomputed for t < 30,
`F:16-19`). `tb = 1.01` for ids 0/1, `0.99` for ids 2/3 (`F:51`, team tiebreak).

| # | Term | Value | Source |
|---|---|---|---|
| 1 | We are dead | `-10 * r^t_d` | `F:53-55` |
| 2 | Teammate dead (if visible) | `-10 * r^t_d` | `F:56-58` |
| 3 | Each enemy dead (if visible) | `+3 * r^t_d` | `F:59-64` |
| 4 | Wood destroyed | `+0.4 * W_us + 0.4 * W_mate - 0.4 * W_e1 - 0.4 * W_e2`, `W += 1 - rel/50` per wood block destroyed by that agent's bomb (owner must be known) | `F:66-69`, `H:153`, `bboard.cpp:76-79` |
| 5 | Chained explosions | `+ longestChainedBombDistance / 200` if `> 1` and (teammate not visible, or both enemies visible). Distance = flame cell index i at which a chained bomb was hit | `F:73-74`, `bboard.cpp:49` |
| 6 | Power-ups, ours | `(0.6*B + 0.7*K1 + 0.2*K2 + 0.4*R) * tb`; B, R, K1 (first kick), K2 (extra kicks) each `+= 1 - rel/100` per pickup in the search | `F:76`, `H:147-150`, `step_utility.cpp:344-367` |
| 7 | Power-ups, teammate | same `/ tb` | `F:77` |
| 8 | Power-ups, each enemy | same, subtracted (no tb) | `F:78-79` |
| 9 | Rushing (if active) | `-(|x-1| + |x0-1|)/300` and a y term toward row 1 (ids 1,3) or row 9 (ids 0,2), using current pos and pos after first ply `x0` | `F:82-96` |
| 10 | Going around (if active) | lane-following pulls, each `/1000`, direction from id, time and teammate radio | `F:99-163` |
| 11 | Team lost | `-20 * r^rel` if we and teammate dead and `aliveAgents < 3` | `F:168-171` |
| 12 | Team won | `+20 * r^rel` if both enemies dead and `aliveAgents < 3` | `F:172-174` |
| 13 | Enemy distance | `-ManhattanDist(us, enemy)/100` per visible enemy (sign flips to flee if 3 alive, teammate dead, both enemies visible) | `F:179-186`, `H:151` |
| 14 | Power-up distance | `-ManhattanDist(us, p)/1000` for every power-up in the root list (list is not updated when picked) | `F:188-193`, `H:152` |
| 15 | Wood distance | `-ManhattanDist/1000` per wood, only if no agent is visible | `F:195-198` |
| 16 | Idle | `-0.001` if root move is IDLE | `F:200`, `H:145` |
| 17 | Blocked move | `-0.1` if last move was blocked and `((timeStep/4 + ourId) % 4) == 0` and root move == blocked move | `F:201-202` |
| 18 | Oscillation | `-0.1` if `sameAs6_12_turns_ago`, same timing gate, and root move == move 6 turns ago | `F:204-205` |
| 19 | Dead ends | `-0.0004` teammate on dead-end path, `+0.0004` per enemy on dead-end path, `-0.001` if our position after ply 1 is on a dead-end path and some agent is branched | `F:207-217` |

Scale summary: death 10 to 30, kill 3 to 23, items 0.2 to 0.7, wood 0.4, distance
pulls 0.01 per cell (enemy) and 0.001 per cell (items), tie-breakers 0.001.
The per-step wood/item counters are zeroed every real turn (`environment.cpp:140-159`),
so only gains inside the search horizon count.

### 1.6 Dead-end map (`F:453-494`)

On the root state: a cell is walkable if passage, power-up or agent (bombs and
flames are not). `n(c)` = walkable 4-neighbours. Every walkable cell with `n < 2`
is a dead end; from each dead end flood-fill (recursive) through neighbours with
`0 < n < 3` (corridor cells), marking `leadsToDeadEnd`. Used only in terms 19.

### 1.7 State tracking in the Python bridge (`src/bboard/environment.cpp:77-530`)

Gorog's simulator state persists across turns and is merged with each observation:
- Flames: `TickFlames` once per real turn (`:80`); bombs that had timer 1 last
  turn are re-created as passive flames with life 3 (`:347-355`,
  `bboard.cpp:307-375`). The observation's `flame_life` is ignored (`:271`, TODO);
  observed flames without a tracked flame object get center id 0 and are never
  popped inside the search.
- Bomb owners: a bomb first seen under an agent gets that agent as owner and sets
  that agent's `bombStrength` (`:318-339`); bombs from fog get owner "unknown" (5).
  Previous-turn bombs are matched to new ones by expected position and timer to
  carry owner and direction (`:356-419`).
- Kick inference: a bomb that reappears one cell away with timer -1 while an agent
  stands on its old cell marks that agent `canKick = true` (`:420-456`).
- Power-ups: power-up cells remembered from last turn that now hold an agent give
  that agent `+1 range`, `+1 maxBombCount` or `canKick` (`:97-117`).
- Ammo: `bombCount` = count of live bombs with that owner (`:505-508`);
  `maxBombCount = max(maxBombCount, bombCount)` for others (`:517-519`); our own
  from `ammo` (`:525`).
- Bombs sorted by timer (`:510-514`) because `TickBombs` only pops from the front.
- `teammate_id == 9` (FFA) throws `"ffa mode not supported"` (`:161-165`).

### 1.8 Simulator quirks of Gorog's fork (relevant to porting)

- Bomb planted with life `BOMB_LIFETIME + 1 = 11`, ticked to 10 at end of step
  (`step.cpp:62`, `bboard.hpp:22`). Explodes 10 steps after placement. Python: 9
  (see section 3). Flames `FLAME_LIFETIME = 4` (`bboard.hpp:25`), ticked at step
  start (`step.cpp:15`), so in-search flames last one step longer than Python's.
  pomcpp2 later changed both to 9 and 3 ("Updated bboard parameters", `2827c8b`).
  Net effect for Gorog: own bombs planted in search are modeled 1 step late,
  flames 1 step long. Root bombs use the observed timer and are correct.
- Chain explosions are recursive and immediate; a wood block destroyed by the
  first bomb becomes a flame, and a second bomb's flame passes through it
  (`bboard.cpp:56-84`). Python stops every ray at that wood in the same step.
- `ExplodeBombAt` uses the bomb's stored strength (`bboard.cpp:155-161`); upstream
  pomcpp used the owner's current strength (`dist1ll/pomcpp@1d209ea
  src/bboard/bboard.cpp` ExplodeBombAt), a bug Gorog fixed.
- Swaps return `false` from `Step` and are pruned by the search (above).
- Ouroboros moves (agent cycles) are disabled (`step.cpp:171-174`); irrelevant 1v1.

### 1.9 Reduction to our 1v1 fully observable setting

In the course env (FFA config, 2 agents, ids 0 and 1, see 3.1) `teammate` is
AgentDummy (9) and the bridge would throw. With teammate and enemy2 treated as
absent (dead, `x < 0`):
- Search becomes `value(m) = min_e v(m,e) + 0.1 * mean_e v(m,e)`, alternating
  nothing: one joint step per ply.
- Enemy budget: `dist < 3` gives 3 (because `seenAgents == 1`), `3 <= dist < 10`
  gives 1, `dist >= 10` gives 0 (enemy IDLE in the whole tree), and at least 2 if
  the enemy stands on a bomb. Depth 5 if branched, else 6.
- Terms 2, 7, 9, 10, 15 vanish (rushing needs both enemies alive, goingAround
  needs the enemy unseen for 3 turns, woods need no visible agent). Term 5 is
  active (teammate not visible). Term 13 is always active: `-dist/100`.
- Terminal terms: with the teammate dead, our death costs `-10 r^t_d - 20 r^rel`
  and the enemy's death gives `+3 r^t_d + 20 r^rel` (enemy2 counts as dead).
  Simultaneous death (a draw, 0 points for us) scores about `-7`, i.e. better than
  losing but far below winning; with our scoring a draw equals 0 for both, so
  this asymmetry is roughly right.
- Leaf early-stop test must become "one of the two agents dead".
- Rushing toward a meeting corner and radio are dead code for us.

Pseudocode (1v1 port):

```
value(state, d):
  best = -inf
  for m in own_moves(state):                     # pruned as in 1.3
    vals = []
    for e in enemy_moves(state, d):               # {IDLE} if d >= budget
      if swap(m, e): continue
      s = step(state, m, e)
      v = value(s, d+1) if d+1 < maxDepth and time_ok(d) else leaf(s)
      vals.append(v)
    score = min(vals) + 0.1 * mean(vals)
    best = max(best, score)
  return best
leaf(s): tick bombs up to 10 times with agents frozen, stop when decided; return eval(s)
```

### 1.10 Eisenach (NeurIPS 2018, 2nd) vs frankfurt

File: `pommerman_cpp@59cdce9 src/agents/eisenach_agent.cpp` (`E:<line>`). Same
algorithm, same constants (`include/agents.hpp` at `59cdce9`, EisenachAgent block:
0.001, 0.98, 0.6, 0.4, 0.2, 0.7, 100, 1000, 0.40, 0.1). Differences:
- Branch budgets: `+1 if dist<3`, `+1 if dist<3 && seenAgents==1`, `+1 if dist<5`
  (`E:600-620`); no `starts_on_bomb` rule. Frankfurt widened 5 to 10.
- Time cutoffs 80/90/95 ms, overtime print at 97 (`E:416-423`): the 2018 limit was 100 ms.
- Rushing and goingAround pulls are `/100` (`E:79-153`), frankfurt `/300` and `/1000`.
- No chained-bomb bonus, no flee mode, no radio, goingAround direction fixed by id
  (`E:105`, `E:120`).
- Leaf early stop tests both team pairings (`E:220`).
- The 2018 simulator predates ython's bomb bounce-back and collision work merged in
  2019 (`git log 0270f7d..33253a8 -- src/bboard/step.cpp`: commits from
  2019-01-31 to 2019-11-08), so eisenach ran on an older kick/bomb-movement
  model. Its 2018 bridge did not receive `bomb_moving_direction` or `flame_life`
  (`bboard.cpp@59cdce9:833-837`).

## 2. Agent47Agent (2018 FFA winner): specification

Entry point: `examples/docker-agent/run.py:14` uses
`agents.state_agent_exploit.StateAgentExploit()` (`A47:` = `YichenGong/Agent47Agent@00bdc1b pommerman/agents/`).
It is a hand-written state machine with a tiny MCTS for two sub-tasks, built on
the 2018 Python forward model. The hybrid design matches Zhou, Gong et al.
(https://par.nsf.gov/servlets/purl/10132605).

### 2.1 Per-turn pipeline (`state_agent.py:58-179`)

1. Parse obs; bombs from strength/life maps (`:59-64`, direction ignored).
2. Dijkstra (unit weights) from own position, Manhattan radius 15; passable = agent
   (non-enemy), power-up or passage (`:381-435`). `update_distance_to_items` gives
   non-passable targets (wood, enemies, bombs) distance = best neighbour + 1
   (`:700-721`).
3. Bomb owner tracking `find_bombing_agents` (`:330-372`): bombs whose life equals
   `DEFAULT_BOMB_LIFE - 1` get owner `board - 11`; on disappearance it searches the
   4 neighbours for a moved (kicked) bomb. This is buggy (off by one in both the
   life test and the id offset; `mcts_inter.py:232` uses `-10`).
4. Persistent escape plan (`:84-150`): if a safe target from a previous turn
   exists and is reachable, follow the Dijkstra path. If the direction repeats and
   the position did not change, it places a BOMB (`:121-124`). If the next cell is
   in a bomb line, it runs the evade MCTS (2.3) over safe directions.
5. State selection (`:155-179`), priority Evader > Attacker > Explorer:
   - Evader if the own cell is in some bomb's line (`EvaderCondition`, `:188-190`).
   - Attacker if `ammo >= 1` and an enemy is within path distance 5 (`:181-183`).
   - Explorer otherwise.

### 2.2 Behaviours

- Danger model `_directions_in_range_of_bomb` (`helper_func.py:190-245`): bombs
  in the same row/column within blast strength (or with a fully bombable straight
  path); chained bombs share the minimum life (`_connect_bomb`, `:247-272`:
  same row/col and distance `< strength + 1` of either). Life threshold 15 means
  every bomb counts regardless of timer.
- `_filter_unsafe_directions` (`state_agent.py:660-687`): drop directions into
  bomb lines, flames, or "bad corners" (4 blocked neighbours); if nothing remains,
  return the bad-corner ones.
- Evader (`:280-328`): `_update_safe_position` (`:438-478`) picks the nearest
  reachable passage (dist < 15) not in any bomb line and not a bad corner
  (>= 2 blocked neighbours and an enemy within 3), ties broken by number of
  threatened cells on the path. No safe cell: random among non-rigid,
  non-flame directions plus Stop.
- Attacker (`state_agent_exploit.py:20-71`): if an enemy is within path distance 3,
  lock it as target (kept while within 4) and run the attack MCTS (2.3) over safe
  directions plus BOMB; if the result is BOMB but `_maybe_bomb` fails, Stop
  (`state_agent.py:161-162`). Else move toward an enemy within 6 if safe. Else Explorer.
- Explorer (`:195-278`): toward power-ups within 15; if wood is adjacent and the
  bomb is safe, BOMB (else Stop); toward wood within 12; else the least-visited
  neighbour from a visit-count map, avoiding the last 6 positions with p = 0.75 and
  avoiding Stop when alternatives exist.
- `_maybe_bomb` (`:589-632`): needs ammo; adds a hypothetical own bomb (life 10)
  and requires a passage within path distance 5 that is not an agent, not in any
  blast line (timers ignored), not a bad corner (>= 3 blocked and enemy within 3),
  not "susceptible to path bombing" (any bomb within path distance < 4 whose
  chained life < Manhattan(me, cell) + 4, `:735-748`), and either off our row and
  column or farther than our blast strength.

### 2.3 MCTS (`mcts_inter.py`, `mcts_inter_exploit.py`, `gameNodes/game_node.py`)

- Budget: stop at 250 root visits or 95 ms (`mcts_inter.py:72`, `:100`).
- Tree depth 1: the root is expanded once into one child per legal own move
  (`game_node.py:116-231`), each child = one forward-model step in which the other
  agents play `DummyAgent.act`, i.e. a uniformly random action (`dummy_agent.py:18-21`).
  Bug: `if not agent_idx` treats enemy index 0 as missing and makes it idle
  (`game_node.py:84-86`).
- Exploit variant (the submitted one): children start at score 100, visits 1;
  selection is greedy on mean score, no exploration term (`mcts_inter_exploit.py:17-29`).
- Simulation (`mcts_inter.py:181-213`): rollout of `randint(1,3)` steps with own
  random valid moves plus BOMB and random opponents; score 100 if the win
  condition holds, else `score_func(obs)`.
- Attack score `score_func_with_target` (`score_func.py:24-88`): -100 if we are
  dead, 100 if the target is gone; else
  `100 - 100 * safe_cells / total_cells` over the target's radius-3 diamond
  (cells not blocked and not in a blast line; total 25) plus `int(25 / dist)`.
- Attack win condition (`score_func.py:154-177`): target has no free neighbour
  (all four are bomb, rigid, wood or agent), or target dead and we alive.
- Evade score (`score_func.py:94-142`): 100 minus 100 if on a bomb, minus
  `25 * (11 - life) / 10` per bomb whose unblocked line reaches us; win = arrive
  at the planned safe cell.
- Final move: child with the best mean score among allowed actions
  (`mcts_inter.py:109-123`); immediate winning child returned directly (`:82-87`).
- Bombs with unknown owner are dropped from the simulated state
  (`game_node.py:348-362`), and debug `print` calls sit in the expansion hot path
  (`game_node.py:74`, `:204`).

Takeaway: Agent47's strength came from conservative rule-based safety (blast-line
filters, safe-cell planning, bomb-placement escape check), not from search. Its
MCTS is shallow and noisy. Useful ideas: chained-bomb timer propagation, the
"bad corner" and "path bombing" checks, and the attack metric "fraction of the
target's radius-3 neighbourhood that is safe" (the same idea as Zhou's trap score).

## 3. Rule differences: C++ engines vs the course forward model

### 3.1 The course game setup (not upstream OneVsOne)

- Games use `PommeFFACompetition-v0` with two agents
  (`student_agents/check_submission.py:45-46`, `configs.py:40-58`): 11x11, 36 rigid,
  36 wood, 20 items, 800 steps, `game_type = FFA`. The `OneVsOne-v0` config would be
  8x8 (`constants.py:12-15`) and is not used. UNVERIFIED for the tournament server,
  verify with the tutors.
- Two agents start at (1,1) and (9,9) (`utility.py:94-97`); no guaranteed wood
  lanes (only for 4 agents, `:124-134`). Walls are placed in mirror pairs
  `(x,y)/(y,x)` and never on the main diagonal (`utility.py:64-75`, `:84-87`).
- Observation has only our own `ammo`, `blast_strength`, `can_kick`
  (`forward_model.py:547-549`); enemy stats must be tracked. `teammate` is
  AgentDummy, `enemies` lists Agent1..3 for agent 0 (`characters.py:25-31`).
  `bomb_moving_direction` and `flame_life` (= remaining life + 1) are provided
  (`forward_model.py:513-537`).
- Course vs upstream playground (`gorogm/pommerman_python@97de305`, 2019): only
  `picked_up_items` counting (`forward_model.py:436`, `characters.py:18-19`),
  observation board copy (`:560`), obs indexing by list position (`:105-117`),
  gymnasium. Game rules are identical to upstream.

### 3.2 Python rules (reference, course `forward_model.py`)

1. Flames: dead flames removed first (hidden item revealed), live ones ticked and
   redrawn (`:143-165`). Flame life 2 (`characters.py:170`): a cell exploding at
   step t is deadly during steps t+1 and t+2 and free at t+3.
2. Agents: target valid unless out of board, rigid or wood (`utility.py:207-231`),
   so moving into flames is allowed and kills. BOMB lays a bomb only if none is
   on the cell and ammo > 0, life `9 + 1`, ticked to 9 in the same step
   (`:190-195`, `characters.py:49-54`, `constants.py:19`): explodes 9 steps after
   placement.
3. Moving bombs: next cell if on board and not power-up or wall (flames allowed)
   (`:203-211`).
4. Swaps: agent-agent both revert; bomb-bomb both revert; agent-bomb only the bomb
   reverts (`:217-254`).
5. Same-target conflicts: two agents or two bombs to one cell all revert, iterated
   to a fixpoint (`:259-289`).
6. Kicks (`:292-366`): if an agent's destination equals a bomb's destination: agent
   stationary means the bomb stops; agent without kick: both revert; with kick the
   bomb goes one cell further in the agent's direction if that cell is on board, no
   agent or bomb wants it, not power-up or wall; else both revert. Applies to
   moving bombs too (an agent stepping into a moving bomb's next cell kicks it).
7. Second fixpoint undoing kicks on late conflicts (`:368-416`); unkicked bombs
   whose destination is their position stop for good (`:418-427`).
8. Pick-ups: only if the agent moved; ammo +1 (cap 10), range +1 (cap 10), kick
   (`:429-436`, `characters.py:56-57`, `:88-95`).
9. Explosions: all bombs tick; life 0 or standing on a flame cell fires; chains
   resolved iteratively in the same step; rays stop before rigid, include and stop
   at wood; pass through agents, bombs, power-ups (destroyed), flames; reach =
   `blast_strength - 1` (`:438-475`, `characters.py:140-148`). Ammo returns on
   explosion.
10. Death: any agent on a flame cell after the step dies; simultaneous deaths are
    a tie (`:489-493`, `:608-626`). Done when <= 1 alive or step >= 800 (`:590-598`).

### 3.3 Differences in dist1ll/pomcpp (and Gorog's fork unless noted)

| # | Rule | pomcpp / Gorog | Python | Fixed in pomcpp2? |
|---|---|---|---|---|
| 1 | Bomb timer | life 10 after placement step (`bboard.hpp:21-22`) | 9 | yes, `BOMB_LIFETIME = 9` (`2827c8b`) |
| 2 | Flame duration | 4, ticked at step start: deadly t+1..t+3 (`bboard.hpp:24`) | deadly t+1..t+2 | yes, 3 (`2827c8b`) |
| 3 | Blast range | `strength` stored as Python value - 1 (inclusive) | `range(1, bs)` exclusive | consistent if converted; pomcpp2 fixed the JSON parser (`7e22bc2`) |
| 4 | Chains through destroyed wood | second ray continues past wood destroyed in same step (`bboard.cpp:56-84`) | every ray stops at that wood | yes (`5c127fd`, `destroyedWoodAtTimeStep`) |
| 5 | Overlapping flames | one flame object per explosion, cells tagged with the center id; a pop clears only cells with its own id (`PopFlame`, `bboard.cpp:191-223`), so two explosions at the same center can clear each other's cells early (UNVERIFIED in practice) | cell stays flame until all flames die | rewritten as per-cell flames (`9acb4c8`), "fixed flame replacement bug" (`6a263e5`) |
| 6 | Bomb entering flames | explodes immediately during bomb movement (`step.cpp:323-326`) | fires in the explosion phase | yes, deferred to after all bombs move (`d8a643e`) |
| 7 | Explosion strength | dist1ll uses owner's current strength in `ExplodeBombAt` | bomb's own strength | Gorog fixed (`bboard.cpp:155-161`), pomcpp2 too |
| 8 | Agent vs moving bomb into same cell | agent moves first, bomb stops (`step.cpp:248-281`) | no-kick agent bounces back, kick agent kicks the bomb | yes (`a92fbd1`, `a3af738`, `6a263e5`) |
| 9 | Kick target contested by another agent's move | agents moved first, board check (`step.cpp:254-279`) | agent desires take priority, kick fails, kicker reverts | yes (`a9b2a3d`, `784cd0e`) |
| 10 | Kicks blocked by bombs moving into the target | partial (`ResolveBombCollision`) | full fixpoint | yes (`6b089f7`, `29f60c4`) |
| 11 | Moving bomb into a power-up | static block (`IS_STATIC_MOV_BLOCK`, `bboard.hpp:122-125`) | blocked | consistent; pomcpp2 adds tests (`784cd0e`) |
| 12 | Swap | both stay; Gorog's `Step` also returns false and the search skips the branch | both revert | n/a (search choice) |
| 13 | Bomb on own cell | `PlantBomb` does not check an existing bomb (`bboard.cpp:167-189`) | no second bomb on a cell | yes, "fixed double bomb placement" (`77cf328`) |
| 14 | Caps | ammo and range uncapped; 4-bit fields limit strength and time to 15; max 5 bombs per agent array (`bboard.hpp:27`) | ammo, range capped at 10 | unchanged |
| 15 | Step limit | none in the step | 800 | n/a |
| 16 | Hidden items | Gorog: unknown under wood (powflag 0) | known to env only | pomcpp2 removed hidden items from state (`3697dad`) |

The pomcpp2 test names quoted above are from `git show <commit> -- unit_test`.
These rows come from code reading; confirm each with a randomized differential
test against `forward_model.py` before trusting any port.

## 4. Feasibility in pure Python (~300 ms on i5-6400)

Inputs: `ForwardModel.step` plus lean copy 24 us on M4 Pro, i5-6400 estimated 3-5x
slower (plan doc, UNVERIFIED). Assume about 100 us per simulated step on the i5.

Frankfurt tree size in 1v1 (assume about 4 legal moves per agent per ply):
- Enemy near (budget 3, depth 5): 16 x 16 x (4 x ~1.5) x 4 x 4 about 25k leaves plus
  about 30k internal steps, each leaf with up to 10 bomb ticks. About 6+ s in Python:
  20x over budget. Gorog needed `-Ofast` C++ on 6 threads and still truncated at 130 ms.
- Enemy far (budget 0, depth 6): 4^6 = 4k leaves plus 5k steps: about 1 s, 3x over.

| Component | Python cost | Verdict |
|---|---|---|
| Dead-end map (121 cells) | < 1 ms | port as is |
| Enemy stat tracking (power-up under agent, bomb owner, kick inference, max concurrent bombs) | < 1 ms per turn | port; exact under full observability |
| Evaluation function (about 20 terms) | tens of us | port |
| Leaf "freeze agents, tick bombs 10x" | 10 ticks per leaf, the dominant cost | replace by a precomputed per-cell explosion-time map with chain propagation, O(bombs x range), shared by all leaves of a node; simulate only moving bombs |
| Exhaustive joint max-min to depth 5-6 | about 6 s | infeasible |
| Joint max-min depth 2 plus own-only plies to 4, safety-filter pruning, iterative deepening | about 1k-3k steps | feasible (UNVERIFIED until measured on the i5 or a throttled core) |
| Root parallelism (6 OpenMP threads) | i5-6400 has 4 cores; multiprocessing costs fork/IPC and RAM against the 500 MB cap | only if tutors allow multiprocessing; design for one core |
| Time control by DFS truncation | biases later root moves in serial code | use iterative deepening with move ordering from the previous iteration |

## 5. Contradictions and additions to `docs/plans/agent-research.md`

1. Plan: "exhaustive max-min over joint moves". Not fully: swaps are dropped,
   enemy IDLE is deduplicated, at depth 2 the enemy only branches around its own
   bombs, and IDLE is assumed for unbranched agents (`F:290-373`).
2. Plan: "opponent branched only when near". Exact rule: `dist < 10` gives 1 ply,
   `dist < 3` gives 2 (3 with one visible agent), enemy on a bomb gives at least 2.
   Eisenach used 5 instead of 10.
3. Plan: "death -10, kill +3". Plus the team terminal `-20 / +20`, discounted by
   `0.98^t`, so in a 1v1 port death is about -30 and a kill about +23.
4. Plan: "item weights (kick 0.7, ammo 0.6, range 0.4)". Kick is 0.7 only for the
   first kick, 0.2 for later ones; each pickup decays `1 - rel/100`; enemy pickups
   subtract; wood is worth 0.4 per block with decay `1 - rel/50`.
5. Plan: "leaf = tick bombs 10 steps". Agents are frozen and flames do not tick, so
   the leaf is a pessimistic "still standing in a blast line" test.
6. There is no iterative deepening in Gorog: fixed depth with time truncation and
   6 root threads. The plan's "iterative-deepening max-min" is a change, not a port.
7. Plan: "1v1, 11x11". The course runs the FFA competition config with 2 agents,
   not `OneVsOne-v0` (8x8). Enemy ammo, range and kick are not in the observation.
8. Plan: template "guesses flame life 2". The course observation contains
   `flame_life` (remaining + 1); use it.
9. Any constants taken from pomcpp1 or Gorog's simulator are off by one for bombs
   (10 vs 9) and flames (deadly 3 vs 2 steps).

## 6. Open questions

- Does the tournament server use `PommeFFACompetition-v0` with two agents, as
  `check_submission.py` does?
- Gorog's leaf evaluation never models escape. Does a frozen-agent leaf at depth 3-4
  (what Python affords) still avoid suicides, or do we need a MinEvadeStep-style
  escape check at the leaf? Needs an A/B test.
- How much of frankfurt's strength comes from search depth vs the -dist/100
  aggression term? Ablate with a Python port.
- i5-6400 per-step cost of our lean simulator: measure on comparable hardware.

# NeurIPS Pommerman docker agents: what is recoverable

Status 2026-12-05. Method: Docker Hub API plus anonymous registry API
(manifests, configs, layer blobs fetched with curl, digests checked). No
container was ever run, created or exec'd. Docker Desktop was started but
never used for pulls; no images or containers were left behind.

Extracted material (untrusted data, study only) lives in
`/private/tmp/claude-501/s/701272290349/scratchpad/research/docker-agents/`:
`takumaynd_hakozakijunctions-notest/L1/BBMServer/` (jar + Python glue) and
`hakozaki_javap_c/` (javap disassembly with local variable names).

## 1. Availability

| Image | Result | Evidence |
|---|---|---|
| `multiagentlearning/*` (hakozakijunctions, dypm.1, dypm.2, eisenach, navocado, skynet955, all four `nips19-*`) | Gone | Registry `tags/list` returns 401 UNAUTHORIZED for every repo; `hub.docker.com/v2/repositories/multiagentlearning/hakozakijunctions/` returns 404; `hub.docker.com/v2/users/multiagentlearning/` returns "User not found". The namespace is deleted. |
| `takumaynd/hakozakijunctions-notest:latest` | Public, extracted | Pushed 2019-09-12, 664 MB, amd64, CentOS 7 base |
| `takumaynd/nips-hakozakijunction3-notest:latest` | Public, extracted | Pushed 2019-09-12; agent layer built 2018-11-27 |
| dypm (any name) | Not found | Hub searches for `dypm`, `osogami`, `takahashi`, `bbmserver`, `hakozaki`, `multiagentlearning`, `nips19`, `nips2018`, `neurips`, `pommerman`, and team names returned nothing relevant |
| eisenach, navocado, skynet955, gorogm, thing1andthing2, neoterics, inspir | Not found outside the deleted namespace | same searches |

The 63 `pommerman` search hits are course images (ECNU `mailecnu/`,
`lorpha/`, TU Delft `tud22-*`, etc.), not NeurIPS entries.

Both takumaynd images contain a byte-identical `BBMServer.jar` (sha256
`39985bad43c0cdd8...`). Its IBM classes are dated 2018-11-14 to 2018-11-22,
before the NeurIPS 2018 finals, and every file carries "(C) Copyright IBM
Corp. 2018". That it is exactly the build that won 2018 is UNVERIFIED, but
author, dates and design match Osogami and Takahashi
(https://arxiv.org/abs/1902.10870).

**dypm is not recoverable.** The only dypm source is still the paper.

## 2. What is inside the hakozakijunctions image

`/BBMServer/` (layer `sha256:0f917db4...`, 2.1 MB):

- `run.sh`: starts `java -Xmx10G -jar BBMServer.jar` (py4j gateway), then the
  Flask `DockerAgentRunner` on port 10080.
- `tt_agent.py`: Python `BaseAgent` that packs `board`, `bomb_blast_strength`,
  `bomb_life`, `alive`, `enemies`, `teammate`, own position, ammo,
  blast strength, can_kick into big-endian buffers and calls
  `BridgeForPython.act` over py4j. It ignores `bomb_moving_direction` and
  `flame_life`, so the Java side reconstructs both from history.
- `requirements.txt`: pommerman pinned to playground commit `e272815`.
- `BBMServer.jar`: 45 IBM classes in `com.ibm.trl.BBM.mains` (bytecode only,
  no `.java` sources), 22 helper classes `ibm.ANACONDA.Core` (matrix utils,
  thread pool), bundled py4j and Apache Commons Math 3.

No decompiler is installed; Homebrew OpenJDK's `javap -c -p -l` was used.
The classes were compiled with debug info, so local variable names survive,
which made the logic readable. Everything below is read from bytecode unless
marked INFERRED. "@N" is a bytecode offset.

### Active call path

`BridgeForPython.act` → `Agent.act` → `BombTracker.computeBombMap` →
`WorstScoreEvaluator_mt.Start/Stop/Get` (tasks call `ForwardModel.Step`
then `WorstScoreEvaluatorSingle.Do3_HighSpeed`) →
`ActionEvaluator.ComputeOptimalAction`.

Dead code in this build: `KillScoreEvaluator` (a learned "tsume" table),
`BinaryTree`, the non-mt `WorstScoreEvaluator.Do`, both `_2step` variants,
`Do3`, `computeBombMap_Old`, the loop-recovery counter, and a
`NormalDistribution` field. The `_2step` classes suggest they tried depth 2
and shipped depth 1.

## 3. hakozakijunctions algorithm spec

### 3.1 Time control and threading

- `Agent.act` records the entry time, calls `Start()`, then sleeps in 3 ms
  slices until 90 ms have elapsed (`Agent.act` @2460-2542, `long 90`), then
  `Stop()` and `Get()`. Wall-clock budget per move: 90 ms for search, plus
  tracking and action selection.
- Worker pool: fixed thread pool of max(1, cores - 1)
  (`GlobalParameter` static init @248-265). One task per core per initial
  state; tasks differ only in their random seeds.
- `Stop()` sets `isRun = false` and then blocks on every `Future.get()`,
  so an evaluation already in progress finishes first. Anytime design.

### 3.2 State tracking from observations (`Agent.act`)

Keeps the last 20 observations (`numPast = 20`, `mapsOld`).

- **Opponent abilities** (`Agent$Ability`, defaults: alive, numMaxBomb 1,
  strength 2, strength_fix -1, kick false, numBombHold 1):
  - If the previous board had ExtraBomb (6) on a cell where an agent now
    stands: numMaxBomb += 1 and numBombHold += 1 (@495-596).
  - IncrRange (7): strength += 1 (@599-684).
  - Kick (8): kick = true (@687-764).
  - An agent standing on a bomb with life 9 has just placed it:
    numBombHold -= 1 and strength = that bomb's power (@1818-1897).
  - If the board has no IncrRange item, no Wood and no Flames left, the
    strength is final: strength_fix = power (@1725-1917). Wood counts
    because it can hide range items; flames because they can hide items
    being revealed.
  - Own numBombHold = obs ammo.
- `maxPower` = largest `bomb_blast_strength` ever seen (init 2, @806-869).
- Item pickups by me are counted (`numItemGet`); unused for decisions.
- **Bomb and flame tracking** (`BombTracker.computeBombMap`, INFERRED from
  structure, not decoded line by line): replays the 20 stored boards
  forward, keeps a bomb list (x, y, life, power, direction), infers motion
  when a bomb with the same power and life-1 appears on an adjacent cell,
  rejects contradictions ("mujun") by simulating flames, and assigns new
  flames life 3. Output: per cell a `Node{life, power, dirs[5]}` where
  `dirs` is the set of still-possible movement directions (0 = static).
  Our framework provides `bomb_moving_direction` and `flame_life`
  directly, so we only need opponent ability tracking.
- Partial-observability memory (`board_memo`, `lastLook`, last seen agent
  positions) and the v1 board-collapse schedule (frames 500/575/650/725)
  are irrelevant for us.

### 3.3 Pessimistic evaluator (`WorstScoreEvaluator_mt`)

**Initial states** (`collectPackInitStates_ALLSTOP`): one state per
combination of possible bomb directions from the tracker. Only the first
bomb is forced static when that is possible; later bombs keep all candidate
directions (looks like a bug: the recursive call goes to the non-ALLSTOP
variant). All bombs get owner -1, so a simulated explosion returns ammo to
nobody.

**Pessimistic opponent abilities**: every agent except me gets kick = true,
numMaxBomb = 3, numBombHold = 3, strength = tracked strength_fix if known,
else maxPower (`Start` @52-116). Same override is passed to ActionEvaluator
(`Agent.act` @2563-2682). I keep my real abilities.

**Tree, depth 1** (`ScoreComputingTask.run`):

1. Loop up to 100 000 iterations while `isRun`.
2. Draw one action per enemy uniformly from 0..5 (bomb included) with
   `rand.nextInt(6)`; absent agents play 0.
3. For each of my 6 actions and each of my teammate's 6 actions: run one
   real forward-model step with the joint action (bomb placement, kicks,
   bomb movement, explosions all exact), hash the result (MD5 over agent
   positions plus board, bomb life, bomb power, bomb direction and flame
   life planes; abilities are not hashed). Evaluate a new successor once
   (`Do3_HighSpeed`); for every joint action, record which successor it
   reached (`actionsList[a0*216 + a1*36 + a2*6 + a3]`).
4. An agent that died in this first step scores 0 with count 1.

In 1v1 the enemy has 6 actions, so random sampling covers the full 6x6
joint matrix within a few hundred iterations. It is effectively an
exhaustive one-ply matrix game.

**Aggregation** (`Get(me, friend)`): for each of my actions a and each
agent i: `min`, `max`, `sum`, `num` of agent i's leaf score over all joint
actions reached. `num` counts (leaf, joint action) pairs, not distinct
leaves. ActionEvaluator uses `worst = min` and `avg = sum / num`.

### 3.4 Leaf score: the pessimistic scenario (`Do3_HighSpeed`)

Horizon `numt = 11` (`WorstScoreEvaluator_mt` static @22), so t = 0..10.

1. **Agent-free rollout.** t = 0 is the successor state. Remove all agents
   and step the forward model 10 times with all actions 0. Bombs tick,
   moving bombs keep moving, chains detonate, wood burns, flames decay.
   Nobody places or kicks bombs after ply 1. This yields a deterministic
   sequence of boards B0..B10.
2. **Earliest-arrival maps** (`computeAgentSteps_HighSpeed`), per agent,
   per t, per cell; 11 means unreachable. Start cell = 0. For t = 0..9,
   moves go to cells that are in bounds, not Rigid or Wood at t+1, not a bomb
   (staying on one's own cell is allowed), and not flames at t+1. Value = min of
   (old value if staying, t+1 if moving). Finally every flame cell at t+1
   is reset to 11. Computed twice: unlimited ("move map", used for
   opponents) and frozen after 4 steps (`numFirstMoveStepsAsFriend = 4`,
   "stay map", used for the teammate).
3. **Contact-time map**, for each scored agent: start cell = 11 at t = 0,
   other cells -inf. For t = 0..9 and each legal move (same legality as
   above, plus no head-on move into a bomb moving toward you), the
   candidate value is the current value, lowered to the earliest time any
   other agent could occupy the target at t+1 (or swap through it, @1799-1901).
   The target keeps the max over incoming moves. Meaning: over all
   bomb-safe paths, the latest "first moment an opponent could be on my
   path". 11 = uncontested.
4. **Score** (verified, @2014-2259):

   ```
   gain[s] = number of cells at t = 10 whose contact value equals s   (s = 0..11)
   gain[s] = max(0, gain[s] - gainOffset)     for s < 11, gainOffset = 0
   score   = sum_s  base^(s - 11) * gain[s]
   base    = rateLevelDouble = 6 if two enemies alive, else rateLevelSingle = 4
   ```

   So the score is the number of cells I can still safely stand on at
   t = 10, where cells an opponent could contest early are discounted
   geometrically (contest at step 9 counts 4^-2 = 1/16, at step 1 almost 0).
   A score of 0 means certain death in the scenario. The threshold 1.5
   used below means "at least two safe cells, roughly".

This is the "pessimistic scenario" of the paper: the opponent's threat is
represented as reachability (it could be anywhere it can reach), not as a
simulated bomb.

### 3.5 Action selection (`ActionEvaluator.ComputeOptimalAction`)

`worst[i][a]` and `avg[i][a]` come from 3.4. Rules run in order; the first
rule that picks an action wins. Rules that only fire in 2v2 are omitted.

1. **Scripted opening "hasami" (pincer)**, threshold 1.0: for pos in
   {4, 5, 6}, hard-coded wood/stand cells along the board edge toward an
   enemy corner, per own id (10: row 1; 11: row 9; 12, 13: column 9).
   Move toward the stand cell if worst[me][dir] > 1.0; bomb there if
   standing on it, ammo > 0 and worst[me][Bomb] > 1.0. Assumes the 11x11
   FFA start corners.
2. **Items**: BFS distance (Rigid, Wood, Flames, Bomb, agents blocked;
   neighbour order up, down, left, right). Walk to the nearest reachable
   item if worst[me][dir] > 1.5.
3. **Wood**: nearest reachable cell with no bomb from which a bomb of my
   strength breaks at least one wood (`numWoodBrakable`, ray stops at Rigid
   or first Wood; counts only whether the count is > 0, not how many).
   If standing there with ammo and worst[me][Bomb] > 1.5: bomb. Else move
   toward it if worst[me][dir] > 1.5.
4. **Attack (the 1v1 core)**, requires a visible enemy:

   ```
   a* = argmin_a  geomean_e( avg[e][a] )  /  ( worst[me][a] + 1e-15 * avg[me][a] )
   ```

   skipping actions with worst[me][a] == 0, first action wins ties. If
   every action has worst 0, retry without the zero filter (pure average).
   It trades the enemy's average survivability against my worst-case one.
5. **Safety cascade** (`findMostSafetyAction`): argmax of worst[me],
   then of avg[me]; random among ties; returns nothing if all actions are
   equal. If all equal and avg[me][Stop] > 0: random action.
6. **Take them with me**: argmin over a of the enemy's avg score.
7. `rand.nextInt(6)`.

Note the priority: items and wood come before attacking. The agent only
attacks when no item is reachable and no wood-breaking spot remains, unless
the attack rule is reached because the safety gate blocked rules 2 and 3.

### 3.6 Kick handling

- Kicks are simulated exactly only in ply 1 (Java port of the playground
  forward model, same variable names such as
  `agent_indexed_by_kicked_bomb`). Opponents are assumed to have kick.
- In the 10-step scenario nobody kicks; paths never enter bomb cells; walking
  head-on into an approaching moving bomb is forbidden. The check uses
  `getBomb(x, x)` instead of `getBomb(x, y)` (@1447-1451), a bug.
- ActionEvaluator never reads `kick`.

### 3.7 Constants

| Name | Value | Source |
|---|---|---|
| search time | 90 ms wall clock | `Agent.act` @2460 |
| threads | cores - 1 (min 1) | `GlobalParameter` @248 |
| horizon | 11 (t = 0..10) | `WorstScoreEvaluator_mt` @22 |
| max sampling iterations | 100 000 | `ScoreComputingTask` @983 |
| rateLevelSingle / rateLevelDouble | 4.0 / 6.0 | `ModelParameter` ctor |
| gainOffset | 0.0 | `ModelParameter` ctor |
| numFirstMoveStepsAsFriend | 4 | `ModelParameter` ctor |
| usualThreshold / attackThreshold | 1.5 / 1.5 | `ModelParameter` ctor |
| opening threshold | 1.0 | `ActionEvaluator` @737 |
| average tie-break weight | 1e-15 | `ActionEvaluator` @2058 |
| opponent assumptions | kick, 3 bombs, strength_fix or max seen | `Start` @52-116 |
| new flame life | 3 | `ForwardModel` @3815, `BombTracker` |
| history length | 20 frames | `Agent.numPast` |

`BridgeForPython.start_game` contains a one-point "grid search" with exactly
these values, so they were the tuned defaults.

### 3.8 Porting to our Python 1v1 agent (assessment, not measured)

- One initial state (we observe bomb directions), 6x6 = 36 joint actions,
  up to 36 distinct leaves. Each leaf costs 1 + 10 forward steps (~0.3 ms
  at our measured 24 us per step on the M4 Pro) plus three reachability
  sweeps of 10 x 121 cells. In pure Python the sweeps are the bottleneck
  (estimate 10-30 ms per leaf, too slow); as numpy boolean shifts over
  11x11 arrays they should take about 1 ms per leaf. Estimated total
  50-100 ms per move on the i5. UNVERIFIED.
- The scenario boards B1..B10 depend only on the successor's bombs and
  board, so leaves with identical bomb sets share a rollout.
- Cheap upgrades the IBM code leaves open: depth 2 for our own moves, using
  `flame_life` and `bomb_moving_direction` directly, kick-aware paths, and
  replacing the item/wood-first cascade with a weighted objective (the
  cascade is why the agent can be passive while items remain).

## 4. Licensing

- IBM code: "(C) Copyright IBM Corp. 2018" in every file, no license file,
  no public repo. All rights reserved: study only, do not copy code. Port
  ideas, re-implement, credit Osogami and Takahashi in the interview.
- The jar bundles Apache Commons Math 3 (Apache-2.0, `META-INF/LICENSE.txt`)
  and py4j (BSD); irrelevant for us.

## 5. As a local sparring opponent

Feasible in principle, but it will not work out of the box in 1v1.

- **Protocol.** The container is the standard 2018 `DockerAgentRunner`:
  `POST /init_agent`, `POST /action` with `{"obs": json, "action_space": json}`
  returning `{"action": n}`, `POST /episode_end`, `GET /ping`
  (playground commit e272815,
  https://github.com/MultiAgentLearning/playground/blob/e272815fd99e6b2e8d25e235a8dadb8b97811eeb/pommerman/runner/docker_agent_runner.py).
  The runner converts JSON lists back to numpy arrays itself.
- **Our framework lacks the client.** `pommerman/helpers/__init__.py`
  references `agents.DockerAgent` and `agents.HttpAgent`, but
  `pommerman/agents/__init__.py` does not export them and the files are
  absent. A sparring wrapper is a ~40-line `BaseAgent` subclass in our own
  code (`requests.post` to `localhost:<port>/action`). `requests` may need
  adding: ask first.
- **It likely crashes in 1v1 (bytecode reading, UNVERIFIED by running).**
  In OneVsOne our framework sets `teammate = AgentDummy` (9), so
  `friend - 10 = -1`. `ScoreComputingTask.run` indexes an array with it
  (@393-399), and so does the attack rule (@3011-3048). The exception reaches
  `BridgeForPython.act`, whose handler calls `System.exit(0)` (@316-324):
  the JVM dies on the first move, and later py4j calls fail.
  Untested workaround without touching their code: in our client, rewrite
  the observation so `teammate` equals the agent's own id. Then
  friend == me, the team rules see one live teammate, and the 1v1 path in
  3.5 is taken.
- **Other constraints.** It needs an 11x11 board (`numField = 11` hard-coded)
  and the FFA start corners for the opening script. The image is amd64
  (Rosetta or QEMU on Apple Silicon, slower), the JVM gets `-Xmx10G` and
  cores - 1 threads, and Java with 90 ms is much faster than our Python
  agent: it is a strong but unfair benchmark, and its timing differs from
  the 500 ms i5 setting.
- Running the jar natively instead of Docker would need py4j plus
  Python 3.6-era glue (`array.tostring()` was removed in Python 3.9), so the
  container is the simpler route.
- Running it at all means executing untrusted third-party code. Keep it in
  the container, without network beyond the mapped port.

## 6. Open

- Confirm the 1v1 crash and the teammate=self workaround by actually
  running the container (needs explicit approval).
- dypm: only the paper. No other NeurIPS 2018/2019 docker images survive
  publicly; gorogm's C++ is on GitHub (see agent-research.md).

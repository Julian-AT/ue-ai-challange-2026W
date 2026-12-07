# GitHub sweep: Pommerman agents and ideas (2026-12-05)

Scope: exhaustive GitHub enumeration for strong agents or ideas not already in
`docs/plans/agent-research.md`. Gorog and Agent47 code are covered by other
agents and skipped here. All downloaded code was read only, never executed.
Clones live in
`/private/tmp/claude-501/s/701272290349/scratchpad/research/github-sweep/`.

## Bottom line

- No new strong agent turned up. The public GitHub landscape beyond the
  already-known repos is almost entirely RL coursework (DQN/PPO/A2C) and
  template-MCTS student agents. None reports results against search agents.
- No JKU student repo from any year (WS2020 to WS2026) has a search agent
  beyond the template MCTS. The only JKU placement data on GitHub is still
  Shlok-Nahar (WS2025, about 5th of 14 in round 3).
- Useful ideas found: MCTS with minimax rollouts for 1v1 (MaxU11), state
  packed into one small uint16 array for cheap copies (MaxU11), an opponent
  attribute tracker plus a documented hidden-pickup blind spot (terryzhao127
  sim-agent), phase-specific policies by step count (JaroslavUrbann).
- BorealisAI `action_prune.py` has several real holes, two of them
  optimistic (it can call a lethal move safe). Details in the last section.
  Recommendation: write our own BFS over (cell, time) on an exact
  bomb/flame timeline instead of porting it.

## Method

| Step | What was run | Result |
|---|---|---|
| Repo search | `gh search repos` with 20 terms from the brief, plus `pommerman` with `in:name`, `in:readme`, `in:description`, and 13 more terms (`pommerman ai/ki/project/course/heuristic/monte carlo/tree search/dqn/rl`, `pommermann`, names of the 2018 teams `dypm`, `hakozaki`, `eisenach`, `navocado`, `skynet955`) | 531 unique repos, about 180 Pommerman-related after filtering |
| Topic | `topic:pommerman` | 11 repos, all already in the list |
| Forks | `gh api repos/MultiAgentLearning/playground/forks --paginate` (196 direct forks; upstream reports 211 in total), then `compare/master...owner:master` for each | 47 forks are ahead of upstream; 16 inspected by commit messages and changed files |
| Code search | `"If you exceed 500 MB of main memory used"`, `"500 MB of main memory"`, `PommeFFACompetition`, `GroupXXXAgent`, `survivability pommerman`, `pessimistic pommerman`, `"agents.BaseAgent"`, `rainbows.cp.jku.at`, `pommerman_students`, and JKU template identifiers (`game_state_from_obs`, `check_single_submission`, `featurize_simple`, `we only play FFA version`, `you only have one enemy in a game`, `convert_flames`, `make_bomb_items`, `very_simple_agent`, `VerySimpleAgent`, `path:student_agents`, `filename:description.txt`) | The JKU docstring string returned 0 hits, though at least four public repos contain it (ZekReshi, justBaul, saba-zia, theMoro). GitHub's legacy code-search API indexes only part of public code, so code search undercounts JKU repos. Repo-name search caught them instead. |
| Web | WebSearch for JKU + Pommerman | Nothing JKU-specific; surfaced `timlacroix/nips2018-agent` and `papkov/pommerman-x` |
| Deep read | About 25 repos cloned with `--depth 1` and read | See tables |

Hits on `Julian-AT/ue-ai-challange-2026W` are our own private repo, visible
only because the search ran authenticated. Excluded.

## JKU student repos, WS2020 to WS2026

Identified by the JKU template (`GroupXXXAgent`/`groupXX`, `student_agents/`,
the "500 MB of main memory" docstring, `game_state_from_obs`) or by an
explicit README.

| Repo | Semester (evidence) | Approach | Quality / strength evidence |
|---|---|---|---|
| [theMoro/pommerman](https://github.com/theMoro/pommerman) | WS2021 (commits Jan 2022, JKU docstring in `project_code/agent.py`) | AlphaZero-style actor-critic net plus MCTS for 0.4 s, imitation learning from SimpleAgent, MinEvadeStep-style filter (`util.py:min_evade_step`), hard-coded "jitter correction" (`util.py:get_jitter_details`) | Already known. No placement given. |
| [ZekReshi/wainbows-and-unyicowns](https://github.com/ZekReshi/wainbows-and-unyicowns) | WS2023 (group02, commits Sep to Nov 2023; the name parodies "rainbows and unicorns") | Template MCTS plus pruning caches and a wood-in-blast-range bomb score (`student_agents/group02/group02/node.py`) | Weak. Pruning check has a bug: `... or actions[opponent_agent.agent_id]` is truthy for any non-Stop opponent action. No results. |
| [ahsan3274/Rainbow-Challenge](https://github.com/ahsan3274/Rainbow-Challenge) | WS2023 (group38, Dec 2023) | Untouched template | None |
| [Hobit2002/XAI_Pommerman](https://github.com/Hobit2002/XAI_Pommerman) | about WS2023 (Oct to Nov 2023; README says it used instructor-provided packages "from a different exercise"; its agents are the JKU template ones) | Not a challenge entry: 81 recorded games (`game_records.csv`) between a reflex agent, template MCTS and a weak DQN, for an XAI visualisation course | Useful only as a small labelled dataset |
| [Shlok-Nahar/pommerman-challenge](https://github.com/Shlok-Nahar/pommerman-challenge) | WS2025 (README) | V1 BFS plus danger map and greedy item pickup; V2/V3 heuristic MCTS plus safety map | README: rank 21/25 (R1), 5/18 (R2), 5/14 (R3); R3 final stage 3W 6L 1D. Already known. Mid-field. |
| [saba-zia/pommerman-mcts-agent](https://github.com/saba-zia/pommerman-mcts-agent) | Probably WS2025 (group17 "Fluttershy", `description.txt` covers rounds 1 to 3; published Jul 2026) | Template MCTS extended to 1148-line `node.py`; item-protection penalty; 0.48 s budget | Weak. Keeps the template's joint-action `choose()`. The 0.48 s loop risks timeouts on the i5. Its `description.txt` "fixes" blast range to `range(1, n+1)`, which is wrong: the engine's flames reach `blast_strength - 1` cells (`pommerman/characters.py:143-146`). |
| [Icyslav/pommerman_students](https://github.com/Icyslav/pommerman_students), [Hoodie-Goodie/pommerman_students](https://github.com/Hoodie-Goodie/pommerman_students) | WS2025 (created 2025-11-29) | Empty repos | None |
| [justBaul/PommermanAI](https://github.com/justBaul/PommermanAI) | WS2026, current semester (group128, created 2026-12-03) | Template DQN (`group128/net_architecture.py`, 12-plane input, `resources/model.pt`) | Early stage; no results |
| [Convidium/pommerman-ai-challenge](https://github.com/Convidium/pommerman-ai-challenge) | WS2026, current semester (group199, created 2026-12-05) | `group199_agent.py` identical to `groupXXX` apart from the class name | Template only |

Not JKU, despite the similar setting:

- TU Darmstadt "Praktikum aus KI 2021/22" (`JohnnyG502/pommermanAI`
  README.txt): Agent007 (improved SimpleAgent), PommerLearn fork with action
  pruning and communication, imitation-learning warm starts. Team 2v2.
- `FrankPfirmann/playground`, 256 commits ahead: DQN with a copy of the
  Skynet action pruner. Same PommerLearn lineage.
- `patriciagschossmann/ba-code`: LMU bachelor thesis on communication.

What top JKU agents did: there is no public evidence. No winning or top-3
JKU agent is on GitHub, and `rainbows.cp.jku.at` is not indexed.
UNVERIFIED: whether earlier winners used search. The data has two points:
template-MCTS variants land mid-field, and a BFS-plus-danger-map agent
improved from 21/25 to 5/14 once safety got better (Shlok README).

## Big triage table (all Pommerman repos with real agent logic)

Legend: S = search/planning, R = rule-based, L = learning. Value is for us:
High / Med / Low / None.

| Repo | Year | Type | What is there | Strength evidence | Value |
|---|---|---|---|---|---|
| [MaxU11/playground](https://github.com/MaxU11/playground) (fork, 19 ahead) | 2021 | S+L | 1v1 UCB-MCTS family: depth-limited, **minimax-rollout MCTS** (`ucb_mr_mcts_agent.py`, depth-2 min over opponent actions inside rollouts, win +1 / own death -2), NN-guided MCTS, custom `env_simulator_fast.py` that packs board plus agent rows into one `uint16` array copied by pickle | Tournament scripts only, no published numbers | Med (ideas: MCTS-MR for detecting forced wins/losses; compact state). Its state tracker overwrites the enemy's ammo/strength/kick with our own values (bug). |
| [terryzhao127/sim-agent](https://github.com/terryzhao127/sim-agent) | 2019-20 | infra | Tracks opponents' ammo, blast strength and can_kick, bomb ownership, and moving bombs from observation history; has tests | README lists inaccuracies | Med (state-tracker design). Documented blind spot: a pickup can go unseen when wood burns and the item is collected on the step the flame clears. |
| [BorealisAI/pommerman-baseline](https://github.com/BorealisAI/pommerman-baseline) | 2019 | filter | `action_prune.py` (see below) | Skynet: 5th NeurIPS 2018 team (paper) | High as a reference for holes; CC BY-NC-SA, do not copy |
| [isscproject/issc-agent](https://github.com/isscproject/issc-agent) | 2019 (NeurIPS 2019 team ISSC_RL) | L+R | RL policy plus SimpleAgent-style Dijkstra rules plus Skynet pruner with `FLAME_LIFE=4`, `NO_KICKING=False` (`issc_agent/action_prune.py:404-407`) | Thanks "skynet" and "dypm" in the README; no placement given | Low |
| [JaroslavUrbann/Pommerman-docker](https://github.com/JaroslavUrbann/Pommerman-docker) | 2019 (NeurIPS 2019 entry) | L | Three Keras policies switched by step count (<60, <180, rest); hand-written 1-step filter with a 1x1-trap check (`action_filter.py`) | None | Low (phase-switching idea) |
| [Ando-Yuki/pommerman-submit](https://github.com/Ando-Yuki/pommerman-submit) | 2019 | L | Skynet pruner plus `simple_agent_cautious_bomb` | None | None |
| [Deep-Agents/Deep-Pommerman](https://github.com/Deep-Agents/Deep-Pommerman) (fork, 37 ahead) | 2019 | L | PPO2 with curriculum, 1v1 tournament config, Skynet-style `filter_action.py` adapted to 1v1 | Blog at deep-agents.github.io; RL vs SimpleAgent only | Low |
| [cooolallen/playground](https://github.com/cooolallen/playground) (fork, 76 ahead) | 2018 | S+R | Rule-based team agents plus a 465-line MCTS helper with reward shaping | None | Low |
| [cinjon/playground](https://github.com/cinjon/playground) (fork, 570 ahead) | 2018 | L | Backplay research code (Resnick) | Paper | None for us |
| [AntonPotapchuk/playground](https://github.com/AntonPotapchuk/playground) | 2018 | L+S | Behaviour cloning notebooks, an MCTS notebook | None | None |
| [joy-kitson/playground](https://github.com/joy-kitson/playground), [conweller/playground](https://github.com/conweller/playground), [guijcr/playground](https://github.com/guijcr/playground), [rmccann01/playground](https://github.com/rmccann01/playground) | 2019-20 | R | Course-level rule agents ("juke bot", A*, aggressive/safe agents) | None | None |
| [timlacroix/nips2018-agent](https://github.com/timlacroix/nips2018-agent) | 2018 | sim | Early C++ forward model (ancestor of `dist1ll/pomcpp`) | None | None (pomcpp known) |
| [dnandha/cpommer](https://github.com/dnandha/cpommer) | 2022 | sim | Cython Pommerman port | None | None (compiled extensions banned) |
| [armandli/bomberman](https://github.com/armandli/bomberman) | 2026 | sim+L | C++ Pommerman forward model plus RL scripts | None | None |
| [softmax-universe/cogame-pommerman](https://github.com/softmax-universe/cogame-pommerman) | 2026 | sim | Nim 2v2 Pommerman with radio | None | None |
| [SunJacques/Bomberman-MCTS](https://github.com/SunJacques/Bomberman-MCTS) | 2025 | S+L | Own Bomberman engine, pure MCTS plus policy-value net with SL pretraining and self-play | None vs Pommerman agents | Low |
| [isaacoselukwue/LVEMARL](https://github.com/isaacoselukwue/LVEMARL) | 2025-26 | L | MAPPO/HAPPO/QMIX ensembles with an LLM vetoing actions | None | None |
| [peey/pommerwarrior](https://github.com/peey/pommerwarrior) | 2018 | L | Q-learning agents | README: 35% vs SimpleAgent | None |
| [plassma/Pommerman-DRL](https://github.com/plassma/Pommerman-DRL) | 2021 | L | rwightman PPO/A2C fork | README: >95% FFA win rate, but learns to evade, not to bomb | None |
| [davnn/deep_pommerman](https://github.com/davnn/deep_pommerman) | 2021 | L | Skynet retraining | None | None |
| [modulabs-ctrl/pommerman-2018](https://github.com/modulabs-ctrl/pommerman-2018) | 2018 | L | PPO plus RND | None | None |
| [wanjads/agent007](https://github.com/wanjads/agent007) | 2022 | R | Improved SimpleAgent (TU Darmstadt) | None | Low (opponent-zoo candidate) |
| [lthiede/PommerLearn](https://github.com/lthiede/PommerLearn) | 2022 | S+L | PommerLearn fork plus action pruning | None | None beyond PommerLearn |
| [koenboeckx/pommerman_mcts](https://github.com/koenboeckx/pommerman_mcts) | 2020 | | README only | | None |
| [nhatminh2947/pommerman](https://github.com/nhatminh2947/pommerman), [tgru/pommerlution](https://github.com/tgru/pommerlution), [theGreatRaphael/pommerman-dqn](https://github.com/theGreatRaphael/pommerman-dqn), [robertert/PommermanRL](https://github.com/robertert/PommermanRL), [annahe04/pommermanproject](https://github.com/annahe04/pommermanproject), [tylertaewook/pommerman-dqn](https://github.com/tylertaewook/pommerman-dqn), [cjy513203427/RL_Pommerman](https://github.com/cjy513203427/RL_Pommerman), [eugene/pommerman](https://github.com/eugene/pommerman), [papkov/pommerman-x](https://github.com/papkov/pommerman-x), [CaptainE/PPO-RND-Pommerman](https://github.com/CaptainE/PPO-RND-Pommerman), [haidertom/Pommerman](https://github.com/haidertom/Pommerman), [tu2id4n/pmm](https://github.com/tu2id4n/pmm), [goodbyeearth/pmm](https://github.com/goodbyeearth/pmm), [VsonicV NIPS2018 x2](https://github.com/VsonicV/NIPS2018_PommermanCompetition_Submission) | 2018-26 | L | DQN/PPO/A2C/A3C coursework or competition RL | At most "beats SimpleAgent" claims | None |
| Java (GAIG framework): `mughees-asif`, `TechnoTwelve`, `Paras-Mistry`, `Animesh-Chourey`, `aduale04`, `ketanchaudhari32`, `scypy/MCTS-Agent`, `kirstencoleman` (contains the AIIDE-19 SFP paper PDF) | 2019-24 | S | QMUL MCTS/RHEA variants: progressive bias, decaying reward, AMAF, root parallelisation | Coursework | Low (the progressive-bias idea is in the literature already) |
| Empty or no agent: `yyyyqi/pommerman_2021`, `aurelieef25/Pommerman`, `Justin452234/Pommerman`, `QizhouD/Pommerman` (.class files), `leary-poken/playground`, the `serpentine/*` hackathon stubs, about 25 forks with 0 to 5 cosmetic commits | | | | | None |

## Ideas worth carrying into our design

1. **MCTS-MR (minimax rollouts) in 1v1** (MaxU11 `ucb_mr_mcts_agent.py`). Run
   a shallow exhaustive joint-action min-max inside each rollout step so
   forced kills and forced deaths are found instead of averaged away. Fits
   our "shallow max-min plus pessimistic eval" target. The idea comes from
   Baier & Winands' MCTS-minimax hybrids (UNVERIFIED that MaxU11 cites them).
2. **Compact state for copying**: the whole state as one small integer array
   (board 11x11 plus info rows). Copying it costs about the same as our lean
   copy; MaxU11 confirms the approach but adds nothing beyond our plan.
3. **Opponent attribute tracking** (sim-agent). Infer blast strength from the
   `bomb_blast_strength` of bombs the opponent places, kick from observed
   kicks, ammo from bombs on the board. Hidden-pickup case: wood burns, the
   flame clears, and the agent steps onto the revealed item in the same step,
   so the item never shows in any observation. Mitigation: on the first
   observed bomb, re-read strength from the bomb maps; assume `can_kick`
   pessimistically after any unexplained pickup opportunity.
4. **Phase-dependent policy** (JaroslavUrbann): switch evaluation weights by
   step count (early items, mid fight, late anti-draw push). Cheap to tune
   with CMA-ES.
5. **Engine facts confirmed from the local source** (`pommerman_students/pommerman`):
   flames reach `blast_strength - 1` cells (`characters.py:143-146`); a bomb
   shows life 9 right after placement (`characters.py:52`, created at
   `DEFAULT_BOMB_LIFE + 1 = 10`, then ticked); flames are created with life 2
   and stay lethal at the end of 3 consecutive steps (`characters.py:170`,
   `forward_model.py:146-157`); moving bombs cannot enter power-ups or walls
   (`forward_model.py:207-210`); the observation includes
   `bomb_moving_direction` (`forward_model.py:511-522,570`), so
   moving bombs are exact. No history heuristic is needed.

## BorealisAI `action_prune.py`: rule by rule

Source: [action_prune.py](https://github.com/BorealisAI/pommerman-baseline/blob/b909bb09283074747eea1ef694d4275a32d9fc1c/action_prune.py)
(commit b909bb0, 362 lines, CC BY-NC-SA 4.0, author Chao Gao). Line numbers
refer to that commit. Everything below comes from reading the code against
our engine source, not from running it (it is untrusted downloaded code).

### Pipeline

`get_filtered_actions(obs, prev_two_obs)` (l.315-326):
1. If our board cell is not in `obs['alive']`, return `[Stop]`.
2. If the previous observation exists, `move_moving_bombs_to_next_position`
   (l.48-85) advances bombs it detects as moving by one cell.
3. `_compute_safe_actions` (l.236-313) with `NO_KICKING=True` and
   `BOMBING_TEST='lookahead'`.
4. Return the set as a list, or `[Stop]` if empty.

### Building blocks

| Function | What it checks | Notes |
|---|---|---|
| `_all_bomb_real_life` (l.91-130) | Effective detonation time per bomb under chain reactions: walks each direction from a bomb; a bomb at `pos` with smaller life whose blast reaches the previously found bomb lowers `min_life`. Iterates over the board until nothing changes. | Fixed-point iteration, O(iter x 121 x 44). Walls stop the walk; agents do not (correct, flames pass agents). |
| `_position_covered_by_bomb` (l.149-175) | Is a cell in some bomb's blast? Per direction, takes the **first** bomb that reaches the cell (`strength - 1 >= distance`) and returns (covered, min real life, max real life) over the up-to-5 bombs found | Range semantics match the engine (`strength - 1`). |
| `_compute_min_evade_step` (l.177-206) | DFS over simple paths: `n = len(parent_pos_list)` is the arrival time. Uncovered cell: return 0 (escaped). Covered and `n >= L` (L = max or min cover life): dead (INT_MAX) if `n <= L + FLAME_LIFE`, escaped (0) if `n > L + 2`. Otherwise recurse into passage or power-up neighbours not on the path. | Timing check: a bomb with observed life L detonates at the L-th step, its flames are lethal at the end of steps L, L+1, L+2, and the cell can be entered at step L+3. So `FLAME_LIFE=2` is exact for our engine. |
| `_check_if_flame_will_gone` (l.208-234) | Intended: a flame group that was flame in both previous observations disappears next step, so treat it as passable | See hole 7: effectively dead code. |
| `_kick_test` (l.328-362) | Kicked bomb must travel more than `strength` cells before its life runs out, without crossing perpendicular blast lines at the wrong time | Disabled (`NO_KICKING=True`). Does not check our own safety after the kick. |

### Action rules in `_compute_safe_actions`

| Action | Allowed when | Code |
|---|---|---|
| Move d | Target is a passage or power-up and either (a) not covered, or (b) `min_evade_step(target) < min_cover_value`. Our own cell is temporarily set to Bomb (if we stand on one) or Passage so paths can or cannot go back through it. | l.243-273 |
| Move into a bomb (kick) | Never, because `NO_KICKING=True` | l.247, l.28 |
| Stop | Always if our cell is not covered; otherwise if `min_evade_step(own cell, path=[None, own]) < min_cover_value` | l.275-288 |
| Bomb | Ammo > 0, no bomb under us, Stop already safe, at least one other safe action, no kick. Then add a virtual bomb at our cell (life = `min_cover_value` if covered else 10, our blast strength), recompute real lives, and require `min_evade_step < new bomb life` | l.290-312 |

### Holes and edge cases

Optimistic means it can call a lethal action safe; conservative means it
rejects a survivable one.

1. **Opponent ignored (optimistic, the big one).** The header TODO admits it
   (l.10). The opponent is a static wall in path search and never places a
   bomb, kicks, or blocks. An escape into a corridor counts as safe even if
   the opponent can seal it next turn. In a 1v1 against a competent bot this
   is how agents get trapped. We need a pessimistic layer (opponent bombs
   now, opponent occupies reachable cells), as in Osogami.
2. **Mixed bombs not chained together (optimistic).** With two bombs covering
   a cell that do not chain (lives L1 < L2), the `min` branch (l.186-190)
   returns 0 ("escaped") for any arrival `n > L1 + 2`, though the L2 bomb
   still covers the cell. The check against max only runs when `n >= L2`. A
   path can therefore end in a cell that will explode later.
3. **Chain detection misses long-range bombs (optimistic).** In
   `get_bomb_real_life` the walk `break`s at the first bomb on a line that is
   not a valid chain link (l.106-112). A farther, stronger bomb whose blast
   passes over that nearer bomb (engine flames pass bomb cells, stopping only
   at rigid walls and wood, `forward_model.py:458-468`) is never checked
   against the original bomb, so its real life can be overestimated.
4. **Simultaneous-move bounce (optimistic).** If we and the opponent target
   the same cell, both bounce back (engine comment,
   `forward_model.py:164-176`). The filter assumes the move succeeds; we may
   stay in a covered cell.
5. **No waiting in the escape search (conservative).** The DFS never inserts
   Stop and never revisits cells. Escapes that need waiting for a flame to
   clear, or that go through cells about to burn out, are missed.
6. **Static board (conservative).** Wood destroyed by pending explosions
   never becomes passable, and current flames are never passable
   (`position_is_passage` fails on flames).
7. **Flame-will-vanish helper is dead code.** Its BFS enqueues neighbours
   that are *agents* (`position_is_agent`, l.230) instead of flames. Our own
   cell is always adjacent to the tested cell, holds an agent, and was never
   a flame in the previous two observations (we would be dead), so the
   function returns False in practice. Effect: conservative.
8. **Stop and Bomb timing is off by one (conservative).** Moves start the
   path as `[position]` (arrival time 1). Stop and the bomb lookahead use
   `[None, my_position]` (arrival time 2 for what is step 1), shifting every
   death window one step earlier. The final comparison (`x < L`) is correct,
   but internal pruning rejects some boundary escapes.
9. **Moving-bomb handling is a heuristic.** `move_moving_bombs_to_next_position`
   detects movement by matching life-1 and strength with the previous
   observation (l.49-58), moves the bomb one cell only (into passage only),
   and then treats it as static. It misses bombs that entered from under an
   agent and future cells on the path. Our observation has
   `bomb_moving_direction`, so this can be exact.
10. **Bomb lookahead gating (conservative).** Bombing is allowed only if Stop
    is safe and some other action is too (l.301). Bombing while all other
    moves are temporarily unsafe but become safe later is never considered.
11. **Interface bugs.** The default `prev_two_obs=None` crashes on
    `prev_two_obs[-1]` (l.319), so the README's `get_filtered_actions(obs)`
    example does not work. `deepcopy` then rebinding (l.318-322) does not
    protect the caller: `move_moving_bombs_to_next_position` mutates the
    caller's `board`, `bomb_life` and `bomb_blast_strength` arrays in place.
12. **Complexity.** `_compute_min_evade_step` is a DFS over all simple paths
    with no memoisation, depth up to about 12 and branching up to 3. Usually
    cheap because an uncovered cell ends a branch at once, but worst case
    exponential in open areas covered by several long-life bombs. The
    literature's "O(121)" describes the idea, not this code.
13. **Fallback.** When nothing is safe it returns Stop instead of the action
    that maximises survival time or the chance that the opponent errs.
14. **Version drift.** Forks change constants without comment: ISSC sets
    `FLAME_LIFE=4` and enables kicking (`issc_agent/action_prune.py:405-407`).
    `FLAME_LIFE=2` is correct for our engine.

### Spec for our exact filter (derived from the above)

- Simulate the bomb and flame timeline exactly for T = max bomb life + 3
  steps with our lean forward model: chain explosions, wood turning into
  flames then passage or item, moving bombs from `bomb_moving_direction`,
  flame lives from `flame_life`.
- Run a BFS over states (cell, t) including Stop, so it is exact and costs
  O(121 x T) instead of exponential.
- A first action is safe if some path survives to time T, or to a time
  after which the cell is never covered again.
- Pessimistic variant: add the opponent's possible bomb at each step from its
  reachable set (Osogami), and mark cells the opponent can reach first as
  blocked for bounce risk.
- Bomb action: insert our bomb and rerun; no "Stop must be safe" gate.
- Tests: randomized differential tests against `forward_model.py` (a
  filter-safe action must never die under any opponent action sequence when
  the pessimistic mode is on).

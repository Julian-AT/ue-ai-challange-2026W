# Round 2 design

I read the seven research reports and the round 1 proposal in full. The core rule claims mostly match the checked framework: flames tick before moves; agent and bomb movement conflicts resolve before bombs tick; chains explode in the same step; and deaths are checked on agents’ post-move cells. See [forward_model.py:143](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:143), [forward_model.py:178](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:178), [forward_model.py:438](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:438), and [forward_model.py:488](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:488).

## 1. Claims I would correct or treat as unverified

| Claim or implication | Finding |
|---|---|
| Some report passages describe the episode as lasting 800 steps. | The configuration sets `max_steps=800`, but this package checks termination before incrementing its counter. Starting at zero, a game that reaches the limit takes **801 environment steps**. The distinction matters for endgame logic. See [envs/v0.py:340](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/envs/v0.py:340) and [envs/v0.py:354](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/envs/v0.py:354). The server may use a different harness; that remains unverified. |
| The remaining wood item posterior is exactly `(20 − items revealed so far) / wood cells remaining`. | `20/36` is the correct initial probability: 20 distinct item cells are selected among 36 wood cells. The later formula is only an approximation. An item can be picked up without appearing in an observation, and an item can be destroyed before it is visible; the observation fields do not include `picked_up_items`. See [utility.py:159](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/utility.py:159), [forward_model.py:148](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:148), and [forward_model.py:547](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:547). Keep a prior, but track uncertainty about pickups and lost items. This is discussed in [learning-hybrid.md §0.3](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/learning-hybrid.md). |
| The reported simulation rates establish the i5 search budget. | They do not. The reports distinguish the official framework step, measured at roughly 14–24 μs on the M4 Pro in busy states, from a simplified list/bitboard step at roughly 4 μs that omits some rules. The i5 slowdown is estimated, not measured. The 24 μs figure is also called a “lean ForwardModel” in [learning-hybrid.md §1.4](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/learning-hybrid.md), which blurs the distinction. Treat 10–14 μs per custom lean step on the i5 as a planning estimate only, then measure on comparable hardware. See [local-rules-and-speed.md §5](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/local-rules-and-speed.md) and [adjacent-games.md](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/adjacent-games.md). |
| The 37 edge cases and speed results are independently reproducible from this workspace. | The report says its scripts and measurements are in a private scratch directory outside the repository. I could check the core mechanics against source, but could not audit those test runs or raw timings. Treat them as report evidence until the scripts or logs are made available. See [local-rules-and-speed.md](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/local-rules-and-speed.md). |
| Weil et al.’s win and tie rates quantify the effect in this tournament’s 1v1. | The reported Table 3 rates are from the official Python environment, against SimplePy, in **four-player FFA**, averaged over five models. The reported SP-MCTS result is 0.78 win / 0.12 tie; TP-MCTS is 0.66 / 0.32. That is strong evidence that the tested opponent branching became too defensive against that opponent, but it is not a 1v1 estimate. The authors themselves describe over-defensive play as a potential explanation. [Weil et al., Table 3 and discussion](https://arxiv.org/html/2305.13206v1). |
| Hypersonic’s beam results predict Pommerman results. | The study’s 1v1 beam result is impressive, but Hypersonic has different bomb timing, movement, collision rules, and scoring. Transfer its local beams, survivability pruning, and opponent prediction as hypotheses to test, not its win rates. [Kowalczyk et al.](https://arxiv.org/abs/2203.09608). |
| Every strong Bomberman agent uses the same survivability design. | The reports establish that it recurs among the agents and sources they found. “Every” is broader than that evidence supports. |
| The recovered hakozakijunctions image is certainly the exact winning 2018 build. | The bytecode analysis is useful, but the report explicitly says the build’s identity as the winning image is unverified. Use its algorithm as a design reference, not as confirmed tournament provenance. See [docker-agents.md §§1–3](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/docker-agents.md). |
| Any reported tournament behavior proves the server uses this exact local package and setup. | The repository establishes the local `PommeFFACompetition-v0` configuration, including 11×11 and FFA mode. It does not contain the tournament harness. The actual server version, seat assignment, timeout measurement, and process model remain tutor questions. See [configs.py:40](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/configs.py:40) and [configs.py:48](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/configs.py:48). |

Other timing details checked against source: bombs are created with life 10 and tick during their placement step; the observation then shows life 9. Blast rays reach `blast_strength - 1` cells and stop at rigid walls or the first wood cell. Kicks and moving bombs are resolved before the bomb tick. See [characters.py:49](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/characters.py:49), [characters.py:143](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/characters.py:143), [forward_model.py:291](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:291), and [forward_model.py:461](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:461).

## 2. What changes from round 1

I keep the exact simulator, simultaneous root evaluation, timed survival search, selective beam, and no neural network at play time. They fit the rules and preserve a simple oral explanation.

I change four parts:

1. **Root choice:** replace regret matching over loosely specified scores with a small robust matrix optimization that combines an opponent model and an adversarial hedge. A pure worst-case choice can overvalue avoiding losses and produce draws.
2. **Search structure:** make a full root joint-action matrix and a bomb-event survival tail the backbone. Use a selective beam for additional tactical and strategic search. Do not run a deep Gorog tree at every node.
3. **Evaluation:** replace the broad lexicographic description with point-differential terminal values and bounded, interpretable survival, trap, progress, and power-up features. Do not use a raw survivability ratio as the score.
4. **Anti-draw behavior:** keep repetition detection, add explicit progress goals, and raise attack pressure when play stagnates. Do not add a blanket draw penalty before confirming how the course ranks draw versus loss.

I also make the hazard timings, hidden inventory uncertainty, and server assumptions explicit. The engine exposes bomb life, blast strength, moving direction, and flame life, but exposes only our own ammo, range, and kick ability. See [forward_model.py:507](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:507) and [forward_model.py:547](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:547).

## 3. Root decision: robust model-weighted matrix

For each root action pair `(our_action, opponent_action)`, search produces a value `Q[a,b]`. The value uses tournament point differential: win `+1`, draw `0`, loss `−1`, plus a small item tiebreak term. The loss is negative because the opponent receives the point. If the course ranks only our earned points and does not value the opponent’s points, that term should change.

The opponent model is a posterior over five simple behavior types, evaluated from the observation before the simultaneous move:

- SimpleAgent-like pursuer: prior 0.30
- cautious item and wood seeker: 0.25
- template-MCTS-like mover: 0.20
- aggressive trapper: 0.15
- random or mostly idle: 0.10

For a deterministic type prediction, use likelihood 0.80 for its selected action and 0.04 for each other action. Keep a 0.03 posterior floor per type so a few observations do not make the agent overconfident.

Use a robust restricted-response objective:

\[
\max_{p,v}\quad (1-\rho)\,p^\top Q\pi + \rho v
\]
\[
\text{subject to }v \le p^\top Q[:,b]\ \forall b,\quad \sum_a p_a=1,\quad p_a\ge0.
\]

Here `π` is the opponent model distribution, and `p` is our root action mixture. Set `ρ=0.35` initially; adjust it from `0.20` to `0.45` using posterior uncertainty. This makes pure model play `ρ=0` and pure worst-case play `ρ=1` measurable endpoints. A small LP is feasible for at most six actions. Randomize only according to the resulting strategy; break exact value ties by a deterministic progress preference.

This is my answer to the max-min versus Nash versus model expectation tension. The safety checks handle concrete hazards; the root policy does not assume the opponent always chooses the single action that makes us draw. Weil et al.’s result supports testing that balance, while Osogami’s pessimism experiment warns that reducing losses can increase ties. Neither result fixes our optimal `ρ`. See [Osogami and Takahashi, §4.2](https://arxiv.org/abs/1902.10870) and [arxiv-sweep.md §§2, 5.2, 5.4](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/arxiv-sweep.md).

## 4. Search structure and parameters

| Component | Initial design |
|---|---|
| Simulator | Compact Python state with a flat cell list and integer bitboards for walls, wood, bombs, and flames. Simulate all movement conflicts, kicks, moving bombs, bomb fuses, chain reactions, wood blocking, flame decay, and post-move deaths. Avoid elementwise NumPy in hot loops. |
| Root | Evaluate every legal joint action pair, at most `6 × 6 = 36`. Generate both actions from the same pre-move state. |
| Safety horizon | Time-expanded horizon `H = max(12, max_observed_bomb_life + 3)`. This covers a bomb placed now through its lethal flames clearing. |
| Exact near search | Search two simultaneous plies fully: root matrix, then all joint responses. That is at most 1,296 second-ply transitions before deduplication. |
| Selective search | Extend to four plies with a global beam width of 64, at most 4 states per our position, and at least 4 retained states per surviving root action. At deeper plies, branch all six opponent actions when interaction is close; otherwise branch its two most likely actions plus the most dangerous tactical reply. |
| Tactical trigger | Treat the agents as close when shortest passable path distance is at most `min(8, max(4, max_blast_strength + 1))`, or when a bomb/kick can affect either agent within two turns. |
| Event extension | Extend up to two additional plies when a bomb can explode within two turns, an agent is in blast range, or a kick changes an escape route. |
| Search budget | Stop at 12,000 simulator transitions or 330 ms, whichever comes first. Keep an absolute 400 ms stop and return the best completed result. Start with a legal fallback before deepening. The 12,000 transition cap is a conservative initial value, not a measured i5 optimum. |

This combines the strengths of the alternatives. Görög-style joint search is valuable at the root and in close tactical states, but its fixed-depth joint tree is too expensive to use broadly in Python. Hakozaki-style one-ply joint evaluation plus a long survival forecast fits the bomb fuse; I use that tail, but not its heavy worst-case inventory assumptions or item-first action cascade. Hypersonic supports a beam with local diversity and survival pruning, but its larger beam and reported win rates do not transfer directly. Decoupled Thompson search remains an ablation, not the default: its Pommerman evidence comes from four-player FFA with a compiled engine. See [gorog-and-fsmts-code.md §§1–2](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/gorog-and-fsmts-code.md), [docker-agents.md §§3.3–3.5](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/docker-agents.md), and [adjacent-games.md §§1, 6](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/adjacent-games.md).

## 5. Evaluation, safety, and draw control

### Evaluation

Use a bounded weighted sum for nonterminal states, retaining separate measures of our safety and the opponent’s safety. This avoids the raw ratio `own worst / opponent average`, which can become unstable when the denominator is small. A clipped log ratio may be logged for analysis, but should not drive the decision.

Initial features:

- Terminal point differential: win `+1`, draw `0`, loss `−1`. Do not add heuristic terms to terminal outcomes.
- Item tiebreak: `+0.001` per item of expected item-count difference, capped at `±0.02`.
- Own survivability: `+0.06 × log1p(safe_end_cells) / log(13)`.
- Opponent survivability: `−0.05 × log1p(model_average_safe_end_cells) / log(13)`.
- Trap pressure: `+0.04 × (1 − opponent_safe_cells / max(1, opponent_reachable_cells))`.
- Progress toward the best attack, useful wood opening, or power-up target: `+0.04` times normalized path-distance reduction.
- Marginal gear advantage: `+0.02` times a normalized ammo, range, and kick advantage.
- Useful wood clearing: `+0.01`, capped at `0.04`, for openings that reduce the route to the opponent or are likely to reveal an item.
- Repetition: `−0.02` when the position and board recur at turns `t−6` and `t−12` without progress.
- Clamp the total nonterminal shaping to `[-0.20, +0.20]`.

These are starting weights for offline fitting, not established constants. Görög’s weighted sum and event timing are useful design precedents; its numerical weights and ring patrol were tuned for four-player team play with partial observability. This game has a visible opponent and an asymmetric 11×11 layout. Keep the repetition detector and progress bias; skip the patrol ring. See [gorog-and-fsmts-code.md §1.5](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/gorog-and-fsmts-code.md) and [arxiv-sweep.md §5.1](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/arxiv-sweep.md).

Use the agent’s own turn counter, not `obs['step_count']`, for endgame features because the local wrapper’s observation counter lags. After turn 600, multiply trap and attack-progress weights by up to 1.5. Leave draw contempt at `δ=0` initially; increase pressure through reachable attack opportunities, item tiebreak value, and loop penalties. A draw should not be made worse than a loss without confirming the tournament ranking rules.

### Safety filter

1. **Exact root transition:** simulate each candidate action against every legal opponent action. Resolve collisions and kicks using the framework ordering. Do not assume a selected move succeeds if both players contest its destination.
2. **Time-expanded reachability:** run BFS over `(cell, time, bomb_signature)`, including waiting. Predict existing bombs, moving directions, chain triggers, blast cells, wood destruction, and flame clearing. A currently observed `flame_life=1` cell clears before the next move; cells with larger flame life can still kill at the end of the move.
3. **Kicks:** handle the selected root kick in the exact simulator. For future BFS edges, allow a kick only if the agent has kick, the beyond cell is legal, and the bomb’s updated position and direction produce a survivable timeline. Recompute and memoize that bomb signature’s timeline. In the pessimistic threat scenario, assume the opponent can kick if its ability is unknown.
4. **Pessimistic bomb:** evaluate one possible opponent bomb placement as a separate scenario, at a reachable legal position on its next move, using inferred range (`2` by default, otherwise the maximum observed, capped at `10`). Do not place a hypothetical bomb on every reachable cell simultaneously. Mark actions that lose their only escape under this scenario as exposed; include that risk in the robust root value. Hard-prune actions only when known hazards make survival impossible or an exact near-term opponent search finds a forced loss.
5. **Scope of guarantee:** the filter guarantees survival only against the hazards and opponent actions it models. It is not a promise of safety against an opponent that repeatedly places future bombs.

This addresses Borealis’ missing waiting, collision, kick, and future-board cases while avoiding an “everything is dangerous” filter. The framework permits movement into flames and checks death after movement, so the timing convention must match the simulator exactly. See [utility.py:207](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/utility.py:207), [forward_model.py:317](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:317), and [github-sweep.md, Borealis filter analysis](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/github-sweep.md).

## 6. Neural network and offline learning

Do not load a neural network during play in the first version. Exact tactical rules and the compact simulator address the highest-risk errors, while a network adds memory, startup, platform, and inference variability without replacing them. The reported Torch import and CPU costs are platform-sensitive and the i5 timings are estimates. See [local-rules-and-speed.md §6](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/local-rules-and-speed.md) and [learning-hybrid.md §§5–8](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/learning-hybrid.md).

Best expected strength per M4 Pro compute hour:

1. Fit a small logistic model to logged states for local outcomes over the next 10–20 turns: own death, opponent death, safe exits, trap creation, and useful item collection. Use visible features only; do not train on hidden item dictionaries.
2. Tune roughly 10–20 search and evaluation parameters with paired boards, swapped seats, and an opponent zoo. Use SPSA or CMA-ES after the hand-built features settle.
3. If search tuning plateaus, train an ExIt-style 32-channel, 4-layer network offline for move ordering. Keep it at play time only if it improves results at equal i5 wall time and stays inside memory limits. It should not be a prerequisite for the agent’s safety or explanation.

## 7. Experiments that would falsify this design

| Test | Reject or revise the design if… |
|---|---|
| Simulator parity | Any mismatch remains across 100,000 reachable state/action cases, including all movement, kick, fuse, chain, flame, and death fields. |
| Safety filter | More than 0.1% of accepted “known-hazard safe” actions die in differential replay under the filter’s stated assumptions, or its missed-safe rate exceeds 1% against an exact small-horizon oracle. |
| Runtime | On an i5-6400 or validated Skylake proxy, p99 exceeds 400 ms or any action exceeds 500 ms. Reduce the transition cap before changing strategy. |
| Root policy | Across at least 2,000 paired games per comparison, the robust policy fails to improve win rate by at least 3 percentage points over pure max-min, or raises held-out opponent losses by more than 1.5 points. Compare `ρ=0`, `ρ=1`, and the adaptive range. |
| Search structure | At equal wall time, the beam and event tail fail to improve point differential by 3 points over one-ply joint search plus survival forecast. Compare against both a shallow full joint search and a decoupled Thompson baseline. |
| Opponent model | The model fails to improve held-out win rate by 3 points, or reduces losses against unmodeled opponents by more than 1.5 points. Remove or simplify it. |
| Anti-draw | Repetition and late progress reduce draws while increasing losses by more than 1.5 points, or fail to increase wins by 3 points against the passive and weak-agent subset. |
| Learned weights | Regression or game tuning fails to beat the hand-set baseline by 2 points on held-out paired boards. Keep the simpler weights. |
| Neural network | Deploy only if a 32×4 model improves win rate by at least 3 points at equal i5 time, with p99 under 400 ms and total process RSS under 400 MB. Otherwise keep it offline. |

## 8. Questions only the tutors can answer

1. Does the server use this exact `PommeFFACompetition-v0` package and its 801-step behavior? Which seat or seats are assigned per pairing?
2. Is the ranking objective point differential, only our earned points, or another tournament score? Are items a per-game or aggregate tiebreak, and how are simultaneous deaths scored?
3. Does the 500 ms clock include agent startup and observation conversion? Is memory capped per agent, per process, or across both agents?
4. Is the agent instance reused between games, and are SciPy, Torch, threads, or multiprocessing allowed by the actual submission harness?
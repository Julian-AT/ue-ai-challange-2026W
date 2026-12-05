# Learning on top of search: what helps at 500 ms, CPU, 1v1 Pommerman

Status: research, 2026-12-05. Builds on `docs/plans/agent-research.md`.
Scope: low-simulation AlphaZero variants, simultaneous moves, value
targets under "draw = 0", opponent modelling, CPU distillation, M4 Pro
compute budget, learned evaluation by tuning. Ends with a recommended
hybrid and the ablations that must justify each part.

Conventions: every claim has a source. "Measured" means I ran it on the
M4 Pro in this session (scripts in the session scratchpad, not in the
repo). UNVERIFIED marks estimates and inferences.

## 0. Facts from our own framework that change the design

### 0.1 Scoring is not zero-sum

Manual, section 4: "A point is only received if one agent wins, while the
opponent is destroyed (in case of a draw both agents receive 0 points). As
secondary evaluation method we use the total number of items collected by
the agents during the games." (`AI_challenge_Manual.pdf`, p. 7). A loss
gives us 0 as well, but gives the opponent a point.

Consequence for utility (inference, UNVERIFIED as tournament policy):
`U(win) = 1`, `U(loss) = -lambda` with `lambda` in `(0, 1]` (how much a
rival's point hurts our rank), `U(draw) = -delta` (opportunity cost, see
section 3), plus a small `epsilon * items` tiebreak term that counts in
every game, including losses. With `lambda < 1` the game is general-sum
and the optimal agent is more risk-seeking than a zero-sum agent.

### 0.2 Competition environment

`student_agents/check_submission.py` builds `PommeFFACompetition-v0` with
two agents. In `pommerman/configs.py` that is 11x11, `NUM_RIGID = 36`,
`NUM_WOOD = 36`, `NUM_ITEMS = 20`, `MAX_STEPS = 800`
(`pommerman/constants.py` lines 8-29). With `num_agents == 2`,
`utility.make_board` lays no guaranteed wood corridor, so all 36 wood
cells are random and symmetric about the main diagonal.

The env reward at the step cap is `-1` for both
(`forward_model.get_rewards`, FFA branch), i.e. the raw env treats a draw
like a loss. That is a training signal choice, not our tournament score.

### 0.3 Items: fixed at reset, hidden, revealed deterministically

Read from code:

- `envs/v0.py reset()` calls `make_board()` then `make_items()` once per
  game. `utility.make_items` (lines 159-175) picks 20 distinct wood cells
  uniformly with Python `random` (not the env's `np_random`, so env seeds
  do not reproduce item layouts) and assigns each a type uniformly from
  {ExtraBomb, IncrRange, Kick}.
- Items live only in `env._items`, never on the board, until the wood is
  destroyed. `forward_model.step` (lines 143-155): when a flame on a cell
  dies, `curr_items.get(position)` is written to the board, else Passage.
  Observations are copies of the board (`get_observations`), so agents
  see Wood, never the item, until reveal.
- Bomb life is `DEFAULT_BOMB_LIFE + 1 = 10` (`characters.py` line 52),
  flame life 2 (`characters.py` line 170). A reveal therefore happens at
  least about 12 steps after the bomb that destroys the wood is placed.

Conclusion: for the agent this is hidden information with an exactly
known prior, not a chance event in the dynamics. Posterior for any
remaining wood cell: `P(item) = (20 - items revealed so far) / (wood
cells remaining)` (20/36 = 0.56 at reset), type uniform 1/3 each. Edge
case: an item revealed and burned in the same tick is never observed;
the count then slightly overestimates (rare).

Search consequence: chance nodes are not worth their branching (4
outcomes per reveal) because reveals mostly fall beyond a 6-10 ply
horizon, except for bombs already ticking. Use the posterior expectation
in the leaf evaluation (value of "wood that will burn within the horizon"
= `P(item) * mean item value`). Ablation 6 checks this against sampled
determinizations.

Two pitfalls:

1. The internal simulator built from observations must use an empty or
   expected item dict. If offline label generation peeks at `env._items`,
   the net learns information it cannot have at play time.
2. The training harness must seed Python `random` too, or item layouts
   are not reproducible.

## 1. Low-simulation AlphaZero variants

### 1.1 Gumbel AlphaZero / MuZero

Danihelka, Guez, Schrittwieser, Silver, "Policy improvement by planning
with Gumbel", ICLR 2022 (https://openreview.net/forum?id=bERaNdoegnO; text
read from the mirror
https://object.cloud.sdsc.edu/v1/AUTH_da4962d3368042ac8337e2dfdd3e7bf3/ml-papers-txt/ICLR/2022/policy_improvement_by_planning_with_gumbel__15d5fc26.txt):

- AlphaZero "can fail to improve its policy network, if not visiting all
  actions at the root".
- Root: sample m actions without replacement with Gumbel-top-k, then run
  Sequential Halving (simple-regret bandit, no problem-dependent
  hyperparameters) over `g + logits + sigma(q)`. `sigma` uses
  `c_visit = 50`, `c_scale = 1.0`, unchanged across simulation counts.
- Policy target: `softmax(logits + sigma(completedQ))`, where unvisited
  actions get the value estimate (zero advantage). Not visit counts.
- Result: on 9x9 Go "Mu Zero fails to learn from 16 or less simulations.
  Strikingly, Gumbel Mu Zero learns reliably even with 2 simulations."
  Same on Ms. Pac-Man with n = 2. m = 4 sampled actions learned slower
  than m = min(n, 16).
- Reference implementation: DeepMind `mctx` (Apache-2.0,
  https://github.com/google-deepmind/mctx), `gumbel_muzero_policy`. JAX,
  so read only; we cannot use it at play time.

Relevance here: the gains are largest when the number of simulations is
small relative to the number of actions. We have 6 own actions (36 joint
pairs, fewer after the safety filter) and can enumerate them all, so
Gumbel sampling adds nothing at play time. Two ideas do transfer:

- Sequential Halving at the root as a budget allocator for iterative
  deepening: search all safe root actions shallow, then spend the
  remaining time on the better half. (Inference, UNVERIFIED for
  Pommerman.)
- Completed-Q policy targets for distillation labels generated with a
  cheap search (section 6).

### 1.2 KataGo efficiency tricks

Wu, "Accelerating Self-Play Learning in Go", https://arxiv.org/abs/1902.10565:

- Claims "a 50x reduction in computation over comparable methods".
- Playout cap randomization: full search (cap N) on a proportion p of
  turns, fast search (n < N) otherwise, record only full-search turns.
  Main run: p = 0.25, (N, n) = (600, 100), later (1000, 200). Reason: the
  value target gets one noisy result per game, so more cheaper games help
  value learning, while policy learning needs deep searches.
- Ablation factors (training time to reach equal Elo, Table 2): playout
  cap randomization 1.37x, forced playouts + policy target pruning 1.25x,
  global pooling 1.60x, auxiliary opponent-reply policy target 1.30x,
  ownership and score targets 1.65x, game-specific features 1.55x;
  product about 9.1x.

Transferable to us: playout cap randomization for data generation;
auxiliary targets (opponent's next action, a per-cell "danger/blast time"
map as the analogue of ownership); hand-crafted input features (our
danger map, reachable area, safe-escape counts); global pooling is cheap
on 11x11. Forced playouts are PUCT-specific and irrelevant if we do not
run PUCT.

### 1.3 Expert Iteration

Anthony, Tian, Barber 2017, https://arxiv.org/abs/1705.08439:

- Expert (MCTS, 10,000 simulations per move) labels positions, apprentice
  (net) imitates, the net then guides the next expert.
- Datasets of uncorrelated positions: one position per game; initial
  100,000 positions from 1,000-iteration MCTS games, then DAgger rounds
  of 100,000 positions sampled by the apprentice's play (3 more batches,
  +120 Elo).
- Tree-policy targets (soft visit distribution) were 50 +/- 13 Elo
  stronger than chosen-action targets despite equal top-1 accuracy.
- Final apprentice roughly matched its MCTS teacher (87/162 games).
- Adding the policy net to MCTS: 97% vs plain MCTS at a 2x slowdown;
  doubling plain MCTS iterations only gave 56%.
- Final ExIt (10,000 iterations) beat MoHex 1.0: 75.3% vs 10k-iteration
  MoHex, 59.3% vs 100k-iteration MoHex.

### 1.4 What happens at our play-time budget

Measured locally (prior notes): lean `ForwardModel.step` + state copy
24 us on M4 Pro, about 12.7k steps in 300 ms; i5-6400 estimate 3-5k
(UNVERIFIED). Measured in this session (section 5): a 64-channel, 6-layer
CNN costs 0.47 ms per forward at batch 1, 1 thread on M4 Pro, i.e. about
20 simulator steps.

So a net-evaluated MCTS gets a few hundred simulations per move, the
regime of Weil/Czech (250-1000 simulations, C++ simulator, 100 ms). Their
best results against the Python SimpleAgent in FFA: SP-MCTS with SL model
0.78 win / 0.12 tie, TP-MCTS (closest opponent branched) 0.66 / 0.32
(https://arxiv.org/abs/2305.13206, Table 3). An exhaustive max-min with a
cheap heuristic leaf gets about 10-20x more nodes for the same time.
UNVERIFIED inference: the net pays for itself only where it replaces many
nodes, i.e. as a frontier evaluator a few plies deep or as a move-ordering
prior, never as the per-node evaluator of a deep tree. Ablation 9 must
decide this at equal wall-clock time.

## 2. Simultaneous moves and joint actions

Literature:

- Lisy, Kovarik, Lanctot, Bosansky 2013, https://arxiv.org/abs/1310.8613:
  SM-MCTS with a Hannan-consistent selection rule (regret matching, Exp3)
  plus exploration converges to an approximate Nash equilibrium; UCT
  selection has no such guarantee.
- Tak, Lanctot, Winands, IEEE CIG 2014
  (https://cris.maastrichtuniversity.nl/en/publications/monte-carlo-tree-search-variants-for-simultaneous-move-games/):
  across nine games, Decoupled UCT performed best despite its
  theoretical shortcomings.
- Bosansky, Lisy, Lanctot, Cermak, Winands, Artificial Intelligence 237
  (2016), https://dke.maastrichtuniversity.nl/m.winands/documents/sm-journal.pdf:
  exact backward induction with alpha-beta bounds and double oracle
  (DOab) is "several orders of magnitude faster than the classical
  backward induction"; online, DOab "depends heavily on the accuracy of
  the used evaluation function"; SM-MCTS with regret matching "is often
  very good, but sometimes it was outperformed by SM-MCTS with UCT
  selection, especially in games that require less randomized
  strategies".
- Becker, Sunberg, "Simultaneous AlphaZero", https://arxiv.org/abs/2512.12486:
  each node is a matrix game; a learned value bootstraps finite-depth
  regret-matching search; learned regret/average-strategy functions warm
  start the solver. Tested on continuous pursuit-evasion and satellite
  custody, not on grid games.
- Mahlau, Schubert, Rosenhahn, "Albatross", ICML 2024,
  https://arxiv.org/abs/2402.03136: fixed-depth search where each node
  builds a normal-form game from sibling nodes and backs up a Logit
  equilibrium; a response model computes a smooth best response to
  opponents of estimated rationality (temperature). The temperature is
  estimated online "using only data from the current game". In contrast
  to AlphaZero, it exploits weak agents in Battlesnake, a simultaneous
  grid game close to ours.
- Weil, Czech et al. 2023 (https://arxiv.org/abs/2305.13206) avoid joint
  actions entirely: SP-MCTS fixes opponents to a deterministic model;
  TP-MCTS branches only the closest opponent. With a poor opponent model
  the agent "gets overconfident in taking bad actions"; when the model
  assumes opponents play too well, play becomes "overly defensive".

Recommendation (inference): at our scale, solve the root exactly. After
the safety filter the root is at most a 6x6 matrix. Compute three
quantities from the same matrix of backed-up values:

1. pure max-min (opponent sees our move; most pessimistic),
2. Nash mixed strategy (LP via `scipy.optimize.linprog`, or a few hundred
   regret-matching iterations in numpy; microseconds at this size),
3. model-weighted value `alpha * min_b M[a,b] + (1 - alpha) *
   E_{b ~ opponent model} M[a,b]` (Gorog's `min + 0.1 * avg` is a fixed
   instance of this).

Below the root, keep Gorog-style max-min with opponent branching only
when the opponent is within interaction range; this is what the 2018/2019
winners did and Bosansky's DOab result says exact backward induction
wins when the evaluation is good. Regret matching inside deeper nodes is
the principled option but costs iterations we do not have; test only if
ablation 2 shows the root mixed strategy matters.

## 3. Value targets that avoid passivity

Evidence:

- Weil/Czech: value target "win (1), draw (0) or loss (-1)", no shaping,
  no discount. With RL, "the agents learn to play passively ... they
  wait for their opponents and evade bombs when necessary", idle actions
  dominate by iteration 50 (Fig. 4), and preliminary self-play "also
  develop[s] a passive playing style". Ties were mostly 800-step
  timeouts, with episodes up to 490 +/- 230 steps.
  (https://arxiv.org/abs/2305.13206)
- Huynh, Cao, Wu 2024 (https://arxiv.org/abs/2407.00662, Appendix Table
  5): game reward death -1, tie -1 (same as death), +1 per enemy death;
  dense exploration reward (item +0.1, bomb +0.005) annealed by
  `alpha = 1 - tanh(1.2 x)` where x is average enemy deaths. Result:
  98.85% vs SimpleAgent, but 30% vs dypm and 4.35% vs gorogm.
- Chess "contempt": the draw score is set away from zero to avoid early
  draws against weaker opponents; risk is reckless play
  (https://www.chessprogramming.org/Contempt_Factor).

Proposal (inference, to be tuned):

- Terminal values: win +1; loss `-lambda` (start at 1); draw at the step
  cap `-delta` with `delta` in {0.25, 0.5, 1}; simultaneous double death
  is a draw for scoring (0 points each) and gets `-delta` too, unless
  ablation shows trading is worth more.
- Item tiebreak: `+epsilon` per item collected with epsilon around
  0.005-0.01, small enough that it never outweighs about a 1% change in
  win probability. Items also raise strength (ammo, range, kick), which
  the leaf evaluation values separately.
- Steps remaining as an explicit input to any learned value and to the
  heuristic leaf. With a draw penalty, quiet positions near step 800
  trend to `-delta`, which automatically raises risk appetite late in the
  game. Without the step feature, the same board at step 100 and step
  790 gets the same value, which is wrong.
- Do not use discounting as the only anti-passivity tool; it penalises
  slow wins but not draws.
- Monitor behaviour, not only win rate: Weil/Czech's main lesson is that
  win rate against weak opponents hides passivity. Log idle fraction,
  unique cells visited per 20 steps, bombs placed, draw rate.

## 4. Opponent modelling against unknown student agents

Evidence:

- Weil/Czech: the right opponent model depends on the opponent; no single
  model performed well against all ("there might not be a single opponent
  model that allows the agents to perform well in all cases").
- Albatross: online maximum-likelihood temperature estimate within a
  single game, then a smooth best response (https://arxiv.org/abs/2402.03136).
- Bayesian Policy Reuse (Rosman, Hawasly, Ramamoorthy, Machine Learning
  2016, https://arxiv.org/abs/1505.00284): select among a library of
  response policies from a belief over task/opponent types updated by
  observed signals.
- Restricted Nash response (Johanson, Zinkevich, Bowling, NIPS 2007,
  https://www.cs.ualberta.ca/~games/poker/publications/NIPS07-rnash.pdf):
  opponent forced to follow the model with probability p, free otherwise;
  p = 0 is Nash, p = 1 is best response; intermediate p trades a little
  worst-case value for much of the exploitation.
- KataGo's auxiliary opponent-reply target improves training efficiency
  1.30x (https://arxiv.org/abs/1902.10565), so an opponent-action head is
  cheap to add to any distilled net.
- Huynh 2024: population of 8 (3 rule-based kept "to prevent from
  forgetting learned skills"), Elo-based matchmaking.

Recommendation (inference):

- Library of a few types, each a cheap policy we can run in our
  simulator: SimpleAgent-like (the framework's `SimpleAgent`, or our
  re-implementation of its rules), template-MCTS-like, very_simple_agent
  (ships in `student_agents/`), random, idle/static, timeout-heavy (Stop),
  aggressive bomber, and "rational" (our own max-min choice).
- Online, per game: posterior over types from observed opponent actions
  with an epsilon-noise likelihood, plus action-frequency statistics
  (idle rate, bomb rate, kick use, suicide-risk tendency). A single
  temperature `tau` of a softmax over our own Q-values for the opponent
  is the minimal version.
- Use the posterior in exactly one place: the root and near-root mixing
  weight `alpha` from section 2 (RNR-style p). Never in the safety filter:
  survival checks stay worst-case. Exploit in offence (predicting that
  the opponent will walk into a trap), not in defence.
- Cross-game memory only if the tournament reuses the agent object
  between games (`BaseAgent.episode_end` exists in
  `pommerman/agents/base_agent.py`, but whether the runner keeps the
  instance is unknown: ask the tutors).
- Test robustness on held-out opponents not in the library; exploitation
  that loses to an unseen style is a net negative because a loss gives a
  rival a point.

## 5. Distillation into a small CNN for CPU

Measured this session, M4 Pro, torch 2.5.1 CPU, conda env
`pommerman_student`, input 18x11x11, conv 3x3 stack + policy/value heads,
`torch.inference_mode`, 200 repetitions:

| Net (channels x conv layers) | Params | 1 thread, bs 1 | 1 thread, bs 64 per sample | 4 threads, bs 1 | dyn. int8 (Linear only), bs 1, 1 thread |
|---|---|---|---|---|---|
| 32 x 4 | 77k | 0.19 ms | 0.105 ms | 0.22 ms | 0.25 ms |
| 64 x 6 | 267k | 0.47 ms | 0.40 ms | 0.31 ms | 0.53 ms |
| 64 x 10 | 414k | 0.72 ms | 0.64 ms | 0.47 ms | 0.76 ms |
| 128 x 10 | 1.5M | 1.47 ms | 2.00 ms | 1.03 ms | 1.65 ms |

Findings:

- Batching helps little on CPU at these sizes (at most about 2x for the
  smallest net, none for the largest), so leaf batching is not a reason
  to restructure the search.
- 4 threads give at most 1.5x at batch 1.
- Dynamic quantization: PyTorch 2.5 supports it for `nn.Linear`, LSTM,
  GRU, Embedding, but not `nn.Conv2d` (conv is static-only)
  (https://docs.pytorch.org/docs/2.5/quantization.html). On a conv net
  it only touches the heads; measured on M4 (qnnpack engine, the only
  one available on arm64) it made inference 5-30% slower. On x86
  (fbgemm/"x86" engine) behaviour may differ: UNVERIFIED, cannot measure
  on this machine. Static conv quantization needs calibration and an
  engine-matched build; not worth the complexity or the interview risk.
  Use fp32.
- i5-6400: 4 cores, 4 threads, 2.7-3.3 GHz, AVX2, no AVX-512
  (https://www.intel.com/content/www/us/en/products/sku/88185/intel-core-i56400-processor-6m-cache-up-to-3-30-ghz/specifications.html).
  Expect the table above to be 2-4x slower per core: UNVERIFIED.
- Threads: intra-op threads default to the core count; "using too many
  threads degrades performance"; for many-threaded applications call
  `set_num_threads(1)`; with OpenMP, separate application threads may get
  separate intra-op pools
  (https://docs.pytorch.org/docs/2.5/notes/cpu_threading_torchscript_inference.html).
  If the graders run several games in parallel on the 4-core box, a
  4-thread torch agent will contend and can hit the 500 ms timeout. Call
  `torch.set_num_threads(1)` and `torch.set_num_interop_threads(1)` once
  at agent construction. Whether multiprocessing is allowed and whether
  games run in parallel is an open question for the tutors.
- Memory: torch import + 8x64 net measured at 264 MB RSS (prior notes);
  every net in the table is under 6 MB of fp32 weights, far below the
  20 MB zip limit.

Sizing rule (inference): at 1-2 ms per eval on the i5, a 64x6 net costs
the same as 40-80 simulator steps. 32x4 is the default candidate; 64x6
only if it wins at equal wall-clock time (ablation 10).

## 6. Compute budget on M4 Pro (14 cores, MPS)

Measured this session, training step (forward + backward + AdamW, batch
512, policy CE + value MSE):

| Net | MPS samples/s | CPU (default threads) samples/s |
|---|---|---|
| 32 x 4 | 81,400 | 2,900 |
| 64 x 6 | 26,800 | 1,020 |
| 128 x 10 | 5,000 | 330 |

Assumptions for the estimates below (UNVERIFIED unless marked):

- 12 worker processes for game simulation and labelling, 2 cores spare.
- Simulator step 24 us per core (measured, prior notes); search overhead
  doubles that to about 50 us per simulated step.
- Label search at 4x play budget: 50k simulated steps, about 2.5 s per
  position per core.
- 8x dihedral augmentation (rules are rotation/reflection symmetric;
  actions must be remapped).
- One position kept per 10 game steps to reduce correlation (ExIt used one
  per game; that is too wasteful here).

| Stage | Estimate |
|---|---|
| Deep labels | 12 / 2.5 s = 4.8 positions/s, about 17k/h, about 415k/day |
| Cheap labels (play budget, about 0.6 s) | about 70k/h, 1.7M/day |
| Training 10 epochs on 415k x 8 augmented, 64x6 on MPS | 33M samples / 26.8k/s, about 21 min |
| One ExIt iteration (deep labels) | about 1 day, dominated by labelling |
| A/B match at reduced budget (about 50 ms/move, about 400 steps/game, both agents) | about 40 s/game/core, about 1,000 games/h |
| A/B match at full 300 ms budget | about 250-350 games/h |

Statistics: the standard error of a score from n games is at most
`0.5 / sqrt(n)`. Resolving a 3-point win-rate difference at about 2 SE
needs on the order of 1,000-2,000 games, i.e. 1-2 hours per A/B test at
reduced budget. Use paired boards (same seed, sides swapped) as common
random numbers; Kocsis and Szepesvari report that variance-reduction
enhancements gave "a speed-up by a factor larger than ten" for SPSA in
poker (https://www.jhuapl.edu/spsa/PDF-SPSA/Kocsis_Szepesvari_MachineLearning06.pdf).
Draw-heavy matchups make results noisier per unit of compute.

Implications: training is cheap; label and game generation dominate.
Playout cap randomization (KataGo) is the right shape: cheap search on
most moves of generated games, deep search on about 25% of positions for
labels. A realistic schedule is 3-5 ExIt iterations in a week, which is
only worth doing after the search agent and its tuning have plateaued.

## 7. Learned evaluation without nets: tuning weights

Methods:

- Texel tuning (https://www.chessprogramming.org/Texel%27s_Tuning_Method):
  minimise squared error between `sigmoid(K * eval)` and the game result
  over logged positions; 64,000 games, about 8.8M positions, about 400
  parameters, local +/-1 search, a local minimum in about 6 hours on 16
  cores; cumulative gain 99.6 Elo, with the author unsure whether this
  reflects a strong method or a weak starting evaluation.
- SPSA (https://www.chessprogramming.org/SPSA): two noisy evaluations per
  iteration regardless of dimension, a game pair `theta+` vs `theta-`;
  Spall's alpha = 0.602, gamma = 0.101; the gain constants are critical.
  Kocsis and Szepesvari: plain SPSA "failed to make progress" in their
  poker budget; variance reduction (common random numbers, antithetic
  deals, sample reuse) was essential.
- CMA-ES: Konen and Bartz-Beielstein (GECCO 2009,
  https://www.gm.th-koeln.de/~konen/Publikationen/evo-reinforce-GECCO2009.pdf)
  found fitness-function design decided success; with the right fitness,
  CMA-ES needed games "to the same order of magnitude as TDL"; feature
  choice mattered by orders of magnitude.

Assessment for us (inference, UNVERIFIED until measured):

1. Texel-style regression gives the most per compute hour first, because
   one batch of logged games yields hundreds of thousands of labelled
   positions and the fit takes minutes. Adapt the target: final-game
   outcome is a weak label in Pommerman (most positions are far from the
   decisive event and many games are draws). Use local outcomes as
   targets: "we die within K steps", "opponent dies within K steps"
   (K about 10-20), fitted by logistic regression on evaluation features.
   That is what the leaf evaluation is meant to predict.
2. SPSA or CMA-ES second, on at most 10-20 parameters that regression
   cannot set: search parameters (opponent branching radius, soft-min
   weight beta, discount, draw contempt delta, loss weight lambda, root
   mixing alpha) and the few eval weights that trade off goals (items vs
   attack vs safety). Objective: shaped score vs the zoo on paired
   boards. CMA-ES parallelises naturally over 12 workers (population of
   about 10 for 10 parameters); SPSA is simpler to explain. Expect about
   2,000 games per CMA-ES generation, 1-2 h each, about 2 days for 30
   generations at reduced budget.
3. Nets last: one ExIt iteration costs about a day of labelling plus
   integration risk (latency, threads, interview).

Order matches chess practice: Texel-style fitting for many evaluation
weights, game-based SPSA for search parameters (Stockfish tunes with SPSA
on fishtest, https://www.chessprogramming.org/SPSA).

## 8. Recommended hybrid

Backbone (no learning; unchanged from the plan):

- Exact state tracker and exact safety filter (worst case over opponent
  actions, never uses the opponent model).
- Root: matrix game over safe joint actions, value from below; action
  chosen by the model-weighted rule from section 2 (fallback: pure
  max-min when the model is uncertain).
- Interior: iterative-deepening max-min with soft-min (`min + beta *
  avg`), opponent branched only within interaction range; Sequential
  Halving style time allocation over root actions.
- Leaf: pessimistic survivability ratio (Osogami), trap score (Zhou),
  expected hidden-item value from the exact posterior (section 0.3),
  steps-remaining-aware draw penalty.
- Terminal utility: win +1, loss -lambda, draw -delta, +epsilon per item.

Learning, in order of expected return per compute hour:

1. Weight fitting by local-outcome logistic regression on logged
   positions (minutes per fit).
2. SPSA/CMA-ES on 10-20 search and trade-off parameters against the zoo
   (days at reduced budget).
3. Online opponent posterior controlling the root mixing weight alpha
   and nothing else.
4. Conditional: ExIt-distilled 32x4 CNN (policy over own actions as the
   root mixed strategy with completed-Q targets, value with the shaped
   terminal utility and a steps-remaining input, auxiliary opponent-action
   and per-cell danger heads), trained from deep offline labels with
   playout cap randomization and DAgger-style data from the agent's own
   play; fp32, 1 thread. Used as root/near-root move ordering and as a
   blended frontier value. Kept only if it wins at equal wall-clock time.

## 9. Ablations required

All A/B tests: paired boards with sides swapped, opponent zoo plus
held-out opponents, at least 1,000 games or an SPRT stop, report W/L/D,
items, idle fraction, p99 move time under an i5-proxy budget (scale the
M4 time budget by the measured i5 factor once known).

| # | Component | Comparison | Pass criterion |
|---|---|---|---|
| 1 | Safety filter | on vs off | fewer self-kills, higher wins (expected large) |
| 2 | Root solver | pure max-min vs Nash LP vs alpha-weighted model | higher score vs zoo, no loss increase vs held-out |
| 3 | Opponent branching | radius and beta sweep | score at equal time |
| 4 | Draw contempt | delta in {0, 0.25, 0.5, 1}, lambda in {0.5, 1} | draw rate down without loss rate up |
| 5 | Step feature | with vs without steps remaining | fewer timeouts at step 800 |
| 6 | Hidden items | ignore vs posterior expectation vs K sampled determinizations | items collected and score |
| 7 | Weight tuning | hand vs regression vs regression + SPSA/CMA-ES | score vs zoo and vs previous version |
| 8 | Opponent model | off vs on; library vs single temperature | gain vs library types, no loss vs held-out |
| 9 | Net use | none vs ordering only vs frontier value vs both | score at equal wall-clock time on i5 proxy |
| 10 | Net size | 32x4 vs 64x6 | score at equal time, p99 latency under 400 ms |
| 11 | ExIt iteration | k vs k-1 | monotone improvement, no passivity drift (idle fraction) |
| 12 | Training pool | zoo vs self-play only | score vs held-out opponents |

## 10. Open questions (for tutors or measurement)

- Is a loss worth anything negative in group rankings (sets lambda)?
- Does the runner reuse the agent instance across games (cross-game
  opponent memory)?
- Are games run in parallel on the grading machine (thread budget)?
- Real i5-6400 slowdown factor for both the simulator and the CNN.

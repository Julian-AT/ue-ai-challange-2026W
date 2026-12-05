# Adjacent games: what the best agents in related simultaneous-move grid games do

Status: 2026-12-05. Scope: lessons for our 1v1, 11x11, fully observable
Pommerman agent (500 ms per move, pure Python, i5-6400) from CodinGame
Hypersonic, the Heidelberg `bomberman_rl` course, Battlesnake, Tron, other
Bomberman work, and simultaneous-move (SM) search theory.

Reading guide: every claim has a source URL. "UNVERIFIED" marks claims that
come from a search-engine snippet, a self-reported README, or my own
inference rather than a primary text I read. Numbers from papers are quoted
as written.

Compute caveat that colours every transfer estimate: the Hypersonic #1 agent
runs a C++ bitboard engine at about 1.45 M simulated actions per 500 ms
(https://arxiv.org/abs/2203.09608, Table 1). Our measured Python step is
about 24 us on an M4 Pro, an estimated 3-5k steps in a 300 ms budget on the
i5 (docs/plans/agent-research.md, unverified on the i5). That is two to
three orders of magnitude fewer nodes. Techniques that win by pruning and
evaluation quality transfer; techniques that win by raw node volume do not.

## TL;DR

1. Every top Bomberman agent found (Hypersonic #1, the Hypersonic
   postmortems, the strongest Heidelberg RL agents, NeurIPS Pommerman
   winners) is built around an exact **survivability check** used to prune
   the root and penalise states in the tree. It is the single most
   repeated ingredient.
2. In Hypersonic, **beam search with heavy pruning beat MCTS 96.6% to 2.2%
   and RHEA 99% to 1%** in 1v1 (https://arxiv.org/abs/2203.09608, Table 3).
   SM-MCTS over joint actions was abandoned as too expensive even in C++.
3. The cheapest large gain in Hypersonic was **opponent prediction by running
   our own planner for the opponent** (with us assumed static): win rate
   19.0% to 44.8% versus the vanilla beam, losses unchanged (19.6%).
4. Battlesnake's most successful 2022 snake (Shapeshifter) and reCurse's
   CodinGame Winter 2024 winner both used **sequentialised paranoid
   alpha-beta** (we move, opponent answers knowing our move) with iterative
   deepening, TT, move ordering, and search extensions. Paranoid is a sound
   lower bound in 2-player zero-sum SM games.
5. Tron's winner (a1k0n) and SM-search studies agree: **evaluation quality
   beats search depth**. Territory (Voronoi, "who reaches it first") plus
   structural features dominated.
6. If MCTS is used, **decoupled UCT (DUCB1-Tuned) or regret matching**, not
   sequential UCT on joint actions; and replace random rollouts with an
   evaluation function. Regret matching shines only where mixing matters.

## 1. CodinGame Hypersonic

Game (from https://arxiv.org/abs/2203.09608, Section 3): 2-4 players, 13x11,
fully observable (box contents visible), simultaneous moves, players may
share cells, bombs explode after 8 turns, range starts at 3, chain
reactions, no kicking, explosions applied before moves. Ranking by
elimination order, tiebreak by boxes destroyed. 100 ms per turn (1000 ms
first). Games last 90-120 turns in 1v1 among top bots.

### 1.1 Kowalczyk et al. 2022, "Developing a Successful Bomberman Agent"

Source for this whole subsection: https://arxiv.org/abs/2203.09608 (PDF read
in full). This agent was #1 of about 2,300 on the Hypersonic arena.

Engine
- C++, two engines. The bitwise engine makes blast propagation constant
  time. Random-agent throughput in 500 ms, 2 players: naive 90k actions vs
  bitwise 1.45 M (Table 1), about 16x.
- The game is treated as infinite (200-turn cap ignored) because top bots go
  passive once boxes are gone.

Helper functions (computed during simulation)
- `estimated_bombs(state)`: for each box that will be destroyed by already
  placed bombs, add gamma^d, d = turns until the explosion.
- `is_survivable(state, player)`: true if the player can survive assuming
  opponents place no new bombs. An 8-turn-deep BFS (8 = fuse length).
- `can_kill(state, player, enemy)`: exhaustive search, true if the enemy can
  trap and kill the player within the next two rounds.

Beam-search evaluation (sum of)
1. +1 per destroyed box.
2. 0.9 * min(5, range) + 0.4 * range.
3. 3.4 * min(2, extra_bombs) + 1.7 * min(4, extra_bombs) + 0.7 * extra_bombs.
4. `estimated_bombs` with gamma = 0.95.
5. 0.05 * distance to other players.
6. If more than 20 boxes remain: -0.04 * distance to centre; else
   -0.1 * average distance to boxes.
7. -1000 if dead.

Note the piecewise item weights: diminishing returns are encoded by
stacking capped terms. That is directly reusable for ammo / range / kick.

Opponent prediction (OP)
- At the start of each turn, run the same search for each opponent,
  assuming all other agents stand still. Then search for ourselves with
  opponents following those predicted action sequences instead of standing
  still. Beam search spends 15 ms in total on opponents (5 ms each was
  enough), MCTS and RHEA needed 10 ms each.

Beam search enhancements and their measured effect (Table 2, 500 games per
pair, versus vanilla ZH-only beam with width 1000)

| Variant | Win | Loss |
|---|---|---|
| ZH (Zobrist dedup of states per level), baseline mirror | 19.0% | 19.0% |
| ZH + OP (opponent prediction) | 44.8% | 19.6% |
| ZH + LB (local beams) | 45.2% | 36.2% |
| ZH + FMP (first-move pruning) | 45.0% | 29.2% |
| ZH + OP + LB + FMP | 57.6% | 22.6% |
| ZH + OP + LB + FMP + SC (survivability checking) | 59.4% | 23.4% |

(The remaining percentage are ties.)

- Local beams (LB): group states by player position, keep at most
  `local_beam_width` = 12 per position, global `beam_width` = 500. Keeps
  diversity of positions.
- First-move pruning (FMP): drop every root action that is not survivable
  (`is_survivable`) or that lets an enemy kill us within two rounds
  (`can_kill`). If any root action leads to enemy death, prune all others.
  Also forces a suicide-kill when the tiebreak guarantees the win.
- Survivability checking (SC): heavily penalise non-survivable states inside
  the beam. Costs about half the simulations (Figures 3-4) yet still wins
  more, and was judged more useful on the arena than locally. Too costly
  to help MCTS or RHEA.

Algorithm comparison (100 ms per turn, cg-brutaltester, 500 matches per
pair, 1v1, Table 3): Beam vs MCTS 96.6%, Beam vs RHEA 99%, MCTS vs RHEA
67.8%. In 3-player games the gap shrinks (Beam beats MCTS 84.2%). On the
arena their MCTS and RHEA bots ranked 183rd and 204th.

Why MCTS lost, in the authors' words: SM-MCTS with up to 10x10 joint actions
per node got too few iterations even with the fast engine, so they used
single-player MCTS with predicted opponents. Random playouts mostly end in
death, so a high death penalty makes MCTS refuse to bomb, while a low one
makes it reckless; it "feels a strong need to place bombs every turn" and
still walks into traps. Weights are much harder to tune for UCT than for
beam search.

### 1.2 Contest postmortems (2016 contest)

Sources: https://forum.codingame.com/t/hypersonic-feedback-strategy/2067 and
https://forum.codingame.com/t/hypersonic-feedback-strategy/2067?page=2

| Player (rank) | Search | Opponent model | Notable |
|---|---|---|---|
| Ixanezis (1st) | DFS with pruning of already-reached states, depth 6-7 (UNVERIFIED: from a search snippet of the CodinGame blog https://www.codingame.com/blog/?p=836, page did not render; a second snippet claimed 30-50+ deep, so the depth is contradictory) | not known | "destroy boxes faster than your opponents" (UNVERIFIED, same snippet) |
| Romka (2nd) | BFS over the graph of all states, depth limited by time (UNVERIFIED, same blog snippet) | not known | |
| kimiyuki (3rd) | Beam search, 10 successors per state, depth 7-8 | none | rough survivability check per state; keep only a few states per player position (same idea as local beams) |
| Royale (4th) | DFS, later iterative deepening, start depth 6 | opponents ignored, but each opponent with a bomb is assumed to drop it on its current cell in the first simulated turn; dying to these "fake" bombs costs less than a real death | Monte Carlo "without much success" |
| reCurse (6th) | GOAP-style A* planning 20-25 turns | Voronoi to favour areas reached before enemies; "leash" check of enemy bombs in next 3 turns removes suicidal nodes | "I was actually losing a lot more to poor score than death" |
| Agade (21st) | Monte Carlo over 10 moves + 8 waiting turns, ~200k simulated turns per turn | first 5 ms assume enemies bomb whenever they can; if no survivable line exists, fall back to optimistic for the rest of the turn | score summed with 0.9^turn ("patience coefficient") |
| BlitzProg (25th) | Monte Carlo with patience discount | pre-search over the 10 moves assuming the opponent drops a bomb; ignore the check if no move survives | |
| ValNykol (37th) | heuristic, no tree | n/a | safety filter: simulate timers, remove moves with no surviving continuation |
| Mikkanu (unranked) | heuristic | n/a | "the key was to find not the closest safe place ... but a safe place as far away as possible" |

### 1.3 What separated #1 from the rest

- In 2016 the top two used exhaustive DFS/BFS with state deduplication
  (UNVERIFIED details, see table). In the 2021 arena, the #1 bot differs
  from good beam searchers mainly through opponent prediction, local beams
  for diversity, and hard survival/kill pruning at the root, each worth
  roughly +25 points of win rate versus vanilla, combining to 57.6-59.4%
  versus vanilla (https://arxiv.org/abs/2203.09608, Table 2).
- Across the field, the recurring split between mid and top bots is
  how they handle the opponent's threat: top bots use a pessimistic check
  (opponent drops a bomb now) for safety but do not plan entirely under
  pessimism, falling back when pessimism makes everything look lost
  (Agade, BlitzProg, Royale above).

### 1.4 Transfer to 1v1 Pommerman

- Directly transferable: the survivability BFS (our fuse is 10, so 10+
  steps), root pruning with a two-turn `can_kill` check, kill-move forcing,
  opponent prediction by self-play of our planner, capped item weights,
  discounting of rewards by time.
- Needs adaptation: Pommerman has bomb kicking and players cannot share
  cells, so `can_kill` must branch over the opponent's kick and block moves.
  Hypersonic's 2-4 player tiebreak on boxes made boxes the main objective;
  for us only kills score, so box destruction matters only as a means to
  items and access to the opponent.
- Budget: width 500 x depth ~15 is far beyond Python. A scaled beam
  (e.g. width 30-60, local width 2-3, depth 10-12) is roughly 3-6k
  expansions, inside our estimated budget. UNVERIFIED: estimate, not
  measured.

## 2. Heidelberg "Machine Learning Essentials" / FML Bomberman

Framework (https://github.com/ukoethe/bomberman_rl, `settings.py` read via
GitHub API): 17x17, 4 agents, crate density 0.75, 9 coins in the tournament
mode, bomb timer 4, bomb power 3, explosion lingers 2 steps, 400 steps, 0.5
s per step, coin = 1 point, kill = 5 points. The provided `rule_based_agent`
is a BFS-to-target script with escape rules, loop detection and a
"bomb when touching crate or opponent" proposal list.

Findings
- The official results page and handouts are not reachable any more (302
  to a 404; mampf PDF returns 401). The course page reportedly said 45
  working agents in 2018/19 played an elimination tournament (UNVERIFIED,
  search snippet of
  https://hci.iwr.uni-heidelberg.de/vislearn/HTML/teaching/courses/FML/bomberman_rl).
- A 2021/22 handout snippet says it "hasn't always been the most complicated
  model which has won the competition" and that groups have won with
  simple but carefully designed models (UNVERIFIED, search snippet of
  https://mampf.mathi.uni-heidelberg.de/mediaforward/medium/31993/manuscript/52c6a8bd4088c1f3dfc1663317b3c3ce.pdf/final_project.pdf).
- RHINE (2026, https://github.com/QinYan03/bomberman-rl-rhine): PPO with 31
  engineered BFS/danger features and a rule-based safety mask removing
  actions that lead to unavoidable death, active in both training and
  evaluation. Against three `rule_based_agent`s: 6.33 points per game versus
  5.04 for the best rule-based opponent, alone in first in 53% of games. In
  the course tournament: 15th of 71 in the initial Elo ranking, 12th of the
  final 16. So a well-engineered PPO+mask agent beat the rule-based script
  locally but was mid-pack among students. An evaluation-only oscillation
  breaker reduced oscillating games from 11 to 0 of 300.
- "Lord Voldemort" (2019, https://github.com/DanHalp/Bomberman_rl) claims a
  naive Q-learning agent beat "a variety of Deep-Reinforcement-Learning
  agents"; no numbers (self-reported).
- I found no public report of an overall Heidelberg tournament winner, and
  no published head-to-head of RL versus search in this framework.

Transfer
- Same lesson as Pommerman (Gao et al. https://arxiv.org/abs/1907.11788):
  RL without a hard safety mask fails; with a mask and engineered features
  it reaches "beats the scripted baseline" level, not top level.
- Anti-oscillation rule at evaluation time is cheap and worth copying
  (Pommerman agents also oscillate when the evaluation is flat).

## 3. Battlesnake

Rules relevant here: simultaneous moves, 11x11 standard board, 500 ms per
move, head-to-head collisions (larger snake survives).

Shapeshifter (JonathanArns), "most successful battlesnake in the world in
2022" with two 1st places and one top 8 at the four elite tournaments
(README, https://github.com/JonathanArns/shapeshifter). Source code read
(`src/minimax/mod.rs`, `eval.rs`, `endgame.rs`, `src/bin/trainer.rs`):
- Search: iterative deepening Best Node Search / MTD(f) over alpha-beta,
  parallel at the root.
- SM handling: paranoid sequentialisation. Our move is chosen at a max node;
  then a min node enumerates the joint moves of all enemies, which are
  applied together with our move. Enemies effectively see our move.
- Transposition table keyed on (board, our pending move), storing best
  joint enemy reply for move ordering; history heuristic on (head square,
  move) for both sides.
- Search extension: if our moves x enemy move combinations <= 1 (forced
  line), depth += 1.
- Quiescence search: at depth 1, continue (up to 5 extra plies in standard
  mode) while any enemy head is within distance 3 of ours. This is the
  Battlesnake analogue of "do not evaluate while bombs/opponent are about to
  interact".
- Endgame solver in duels after turn 50 based on area separation.
- Evaluation: weighted, tapered (separate early and late weights blended
  by turn) terms: own health, lowest enemy health, length difference,
  food control, area control difference (multi-source BFS territory),
  tail control, food distance, parity.
- Weight tuning: genetic algorithm over the weight vector by self-play
  (`trainer.rs`: population, run games, sort by wins, next generation).
- Fallback: if the search proves a shallow loss in multi-snake games, use
  an MCTS move instead (does not apply to duels, `S > 2`).

Other Battlesnake sources
- coreyja, "Minimax in Battlesnake"
  (https://coreyja.com/posts/BattlesnakeMinimax/Minimax%20in%20Battlesnake/):
  paranoid vs MaxN; paranoid allows alpha-beta, MaxN does not; evaluation by
  flood-fill area control. No measurements.
- Asymptotic Labs 2020 postmortem
  (https://medium.com/asymptoticlabs/battlesnake-post-mortem-a5917f9a3428,
  403 for automated fetch): topped the global arena within about a week on a
  desktop GPU with an RL policy, where alpha-beta overrides the policy only
  when it proves a forced win or a forced loss (UNVERIFIED, search snippet).
- Schier et al., SKILL 2019 "Adversarial N-player Search using Locality for
  the Game of Battlesnake" (https://dl.gi.de/handle/20.500.12116/29001, PDF
  read): IDAPOS, iterative deepening that at each depth plays out only
  snakes whose head is within Manhattan distance 2 x depth of ours, using
  alpha-beta when exactly one opponent remains and MaxN otherwise. Placed
  2nd in a regional intermediate division. Same idea as Gorog's "branch the
  opponent only when near".
- battle-snake-tiger (https://github.com/josefo727/battle-snake-tiger,
  self-reported): iterative deepening alpha-beta over a two-layer serialized
  duel tree; "a depth starts only if its predicted cost fits in the time
  left"; answers about 130 ms before the deadline; about 30% wins in duels
  against Shapeshifter.
- AlphaZero-style Battlesnake: Albatross (https://arxiv.org/abs/2402.03136)
  learns a smooth best response equilibrium and is said to exploit weak
  agents in Battlesnake, unlike AlphaZero; abstract only, no numbers read.

Transfer
- Shapeshifter is the closest published analogue of what we want: a
  sequentialised max-min with ID, TT, ordering, forced-move extensions,
  proximity-triggered quiescence, tapered evaluation, GA-tuned weights.
  In Pommerman, the quiescence trigger should be "a bomb that can hit
  either agent will explode within k ticks" or "agents within blast range".
- Paranoid sequentialisation suits us because the score is asymmetric:
  a loss costs us the match, a draw costs nothing extra. Being robust to the
  worst reply is cheap insurance. It will, however, make the agent too
  timid in close quarters (it assumes the opponent always guesses our
  move); see Section 6 for the bounds trick.

## 4. Tron (Google AI Challenge 2010, CodinGame Tron, Light Riders)

a1k0n (winner, 2010), https://www.a1k0n.net/2010/03/04/google-ai-postmortem.html
- Alpha-beta minimax over several moves; when time runs out, discard the
  unfinished ply and use the best move of the previous completed ply.
- Evaluation is the story: Voronoi territory (cells each player reaches
  first), then edges counted as well as nodes; weights fitted by regression
  on about 11,691 games (K1 = 0.055 nodes, K2 = 0.194 edges). Articulation
  points computed exactly; a "chamber tree" so that only space bordering
  the opponent (the battlefront) is contested. The battlefront logic beat
  the previous version 12-1.
- Separated endgame: switch to 1000 x (own component - opponent component),
  plus checkerboard-parity upper bounds to cut the endgame search.
- Quotes: "a better evaluation heuristic will always beat deeper minimax
  searches"; "Anything you can do to make your evaluation function smarter
  will result in improved play in the long run."
- How he sequentialised simultaneous moves is not stated in the postmortem
  (UNVERIFIED).

Janzert (https://janzert.com/tron/): alpha-beta, ID, TT with two-entry
buckets, bitboards, Voronoi and 2-connected chambers; when players are
separated, search each alone. About 7 plies with ~30k nodes per turn in the
open game, 20 later, 40 in the endgame. His pure UCT bot was weaker.

CodinGame Tron forum (https://forum.codingame.com/t/tron-battle-aka-line-racing-multiplayer-challenge-discussion/49?page=2):
anecdotal; gold-level bots use Voronoi + minimax depth ~5 against the
nearest opponent only; posters repeat that the evaluation matters more than
the search.

Riddles.io Light Riders: no winner write-up found.

Transfer
- "Safe territory" is the Pommerman analogue of Voronoi: cells we can reach
  before the opponent and that are not covered by a flame at arrival time.
  Zhou et al.'s trap score (1 - opponent safe area / reachable area,
  https://par.nsf.gov/servlets/purl/10132605) is the same idea.
- Mode switch when separated: if no path exists between agents (walls,
  wood, bombs), the game is a single-agent item race; search only
  ourselves and maximise items while avoiding draws.
- Fit evaluation weights from data (a1k0n's regression, Shapeshifter's GA),
  rather than hand-tuning.

## 5. Other Bomberman work

- Perez-Liebana et al. 2019, "Analysis of Statistical Forward Planning
  Methods in Pommerman" (https://ojs.aaai.org/index.php/AIIDE/article/view/5226,
  PDF read): MCTS and RHEA with 200 iterations per tick, look-ahead 12,
  uniform random opponent model, 200 games per setup. FFA, full
  observability, one agent vs three RuleBased: MCTS 46.5% wins / 42% ties
  / 11.5% losses, RHEA 33% / 22% / 45%. RHEA lays about 30 more bombs per
  game and suicides more often; MCTS plays safer and ties more. They list
  opponent modelling and trap detection as the missing pieces.
- Coder One "Bomberland" (2021-22, https://github.com/coderonehq/bomberland):
  no winner write-ups found.
- reCurse's CodinGame postmortems show the modern pattern for
  simultaneous-move grid contests, though not Bomberman: Winter 2024 winner
  used a ~98k-parameter PPO policy for move ordering plus alpha-beta with
  4 candidate moves per player and pessimistic sequentialisation, reaching
  depth 2-3 with ~100 NN evals per 50 ms turn
  (https://gist.github.com/reCurs3/fea106bea9c55389706e959b97f956c0);
  Summer 2024 2nd place used PUCT + DUCT with a 39k-parameter net, and found
  "It was better to act from seven (on average) shallower searches than a
  single deeper one" with differing random seeds and voting
  (https://gist.github.com/reCurs3/40793036b9800472eb219136a33f6997).

## 6. Simultaneous-move search: theory with practical guidance

### 6.1 Models

- Serialized (sequentialised) tree: one player moves first, the other moves
  with knowledge of it. If the opponent moves second, the value is a lower
  bound for us; if we move second, an upper bound (Lemma 4.1 in Bosansky
  et al., https://dke.maastrichtuniversity.nl/m.winands/documents/sm-journal.pdf).
  Paranoid max-min = lower bound.
- Stacked matrix game: each node is a matrix of joint actions; exact value
  needs an LP per node (backward induction).
- SMAB (Saffidine, Finnsson, Buro, AAAI 2012,
  https://ojs.aaai.org/index.php/AAAI/article/view/8148): alpha-beta-like
  sound pruning for stacked matrix games via bounds and LP feasibility.
- DOαβ (Bosansky et al., IJCAI 2013, https://ijcai.org/proceedings/2013/19;
  journal version above): double oracle (start with a restricted matrix,
  add best responses until no improvement) plus serialized alpha-beta bounds.
  When the lower (we first) and upper (we second) serialized values coincide,
  the node has a pure equilibrium and no LP is needed. Offline it is
  "several orders of magnitude faster than the classical backward induction".

### 6.2 Empirical comparisons

| Study | Setting | Result |
|---|---|---|
| Lanctot, Wittlinger, Winands, Den Teuling 2013, Tron (https://dke.maastrichtuniversity.nl/m.winands/documents/sm-tron-bnaic2013.pdf) | 4 boards, 500 games per pair | DUCB1-Tuned (max final move) best, 62.3% overall; RM 53.1%; sequential UCT variants 51.4-54.3%; Exp3 worst 35.5%. On a small 6x6 board RM is best (52.2%) because mixing matters there. Deterministic strategies are better on large boards because mistakes are easy to exploit. Tuned C = 1.5, gamma(Exp3) = 0.3, gamma(RM) = 0.3. |
| Tak, Lanctot, Winands 2014, 9 GGP games (https://cris.maastrichtuniversity.nl/en/publications/monte-carlo-tree-search-variants-for-simultaneous-move-games/) | DUCT, sequential UCT, Exp3, RM | Best variant depends on game and opponent; tuning harder than in sequential games; DUCT best overall despite theoretical weaknesses (abstract only). |
| Lisy, Kovarik, Lanctot, Bosansky, NeurIPS 2013 (https://arxiv.org/abs/1310.8613) | theory | Hannan-consistent selection (RM, Exp3) with averaged strategies converges to an approximate NE; UCT does not converge in general (citing Shafiei et al.). |
| Bosansky et al., AI journal 2016 (https://dke.maastrichtuniversity.nl/m.winands/documents/sm-journal.pdf), 1 s per move, 1000+ matches per cell | Goofspiel, Oshi-Zumo, Tron 13x13, random games, pursuit-evasion | DOαβ with a good evaluation beats sampling methods that use random rollouts (Tron: 53.8% vs UCT, 78.2% vs OOS). Once sampling methods also use the evaluation instead of rollouts, UCT beats DOαβ 57.3% in Tron and RM also beats it; UCT beats DOαβ 88.2% in Oshi-Zumo. With a weak evaluation (Goofspiel), DOαβ loses to everything. Exp3 is the weakest in general. Adding random tie-breaking to UCT fixes non-convergence issues. Reusing the subtree from the previous move is free and recommended. |
| Kowalczyk et al. 2022 Hypersonic (https://arxiv.org/abs/2203.09608) | 100 ms, C++ | SM-MCTS over joint actions impractical; beam (planning-centric) beats MCTS 96.6%. |

### 6.3 Guidance for our case (my synthesis, not measured)

- The evaluation is the deciding variable in every comparison above. A good
  evaluation lets depth-limited max-min compete with or beat MCTS; MCTS with
  random playouts is the weakest choice in Bomberman-like games, where
  random play mostly suicides (Hypersonic, Section 1.1; Pommerman SFP,
  Section 5).
- Use the serialized lower bound (max-min) as the default decision rule,
  and also compute the upper bound (min-max, we move second) at the root
  when time allows. If both agree on the best move, play it; if they
  disagree, the position needs mixing (a standoff). Only then solve the
  small root matrix (6x6 joint actions after pruning) with regret matching
  or an LP and sample. This is the DOαβ insight applied at the root only.
  UNVERIFIED: how often Pommerman positions need mixing is unknown.
- If we build MCTS instead: decoupled UCT with UCB1-Tuned or regret
  matching, evaluation at leaves instead of rollouts, randomised
  tie-breaking, subtree reuse between turns. Expect it to need far more
  iterations than we have in Python.

### 6.4 Anytime search and time control (Python)

- Iterative deepening; return the best move of the last completed iteration;
  discard partial iterations (a1k0n, tiger). Order the root by the previous
  iteration's best move so a partial iteration can still be used safely if
  its first move was fully searched (standard practice, UNVERIFIED for our
  setting).
- Start a new depth only if its predicted cost (previous iteration time x
  observed branching growth) fits in the remaining budget (tiger engine,
  above).
- Keep a hard margin. Battlesnake bots reply about 130 ms early at 500 ms;
  our grader runs on an i5-6400, so budget about 300 ms of search and
  measure p99 on the target-like CPU.
- Check the deadline every N nodes, not every node, via
  `time.perf_counter()` (https://docs.python.org/3/library/time.html#time.perf_counter).
- Disable the cyclic garbage collector during the move
  (`gc.disable()` / `gc.enable()`, https://docs.python.org/3/library/gc.html)
  and collect between moves, to avoid collector pauses inside the budget.
  UNVERIFIED: size of the benefit for our allocation pattern; measure.
- Reuse work across turns: keep the TT and the predicted opponent plan
  (Bosansky Section 5.2 shows subtree reuse is harmless in SM games).

## 7. Top 10 transferable techniques, ranked by expected impact

Ranking is my judgement for 1v1 Pommerman under 500 ms Python, weighted by
measured effect where one exists.

1. **Exact survivability filter at the root plus survivability penalty in
   the tree.** Hypersonic FMP alone: 19.0% to 45.0% wins vs vanilla; SC adds
   more on the arena. Every strong Bomberman agent has it (Hypersonic #1,
   kimiyuki, ValNykol, RHINE's mask, Gao et al.). Must model kicks and our
   10-tick fuse.
2. **Two-turn exhaustive "can the opponent kill me" check and kill-move
   forcing** (Kowalczyk `can_kill` + FMP). Prune any root move after which
   the opponent has a forced kill within 2 turns; if a move forces the
   opponent's death, play it. Directly targets the only thing that scores.
3. **Opponent prediction by running our own planner for the opponent**
   (us assumed static), then planning against that sequence. Hypersonic:
   19.0% to 44.8% wins with no extra losses, 5 ms per opponent. Cheap and
   explainable.
4. **Pessimistic safety, non-pessimistic planning, with fallback.** Check
   safety assuming the opponent bombs now (Royale, BlitzProg, Agade,
   Osogami's pessimistic scenarios); plan the rest with the predicted
   opponent; if pessimism leaves no surviving move, relax it instead of
   giving up. Avoids both suicides and paralysis.
5. **Evaluation quality over depth: safe territory and trap features.**
   Voronoi-style "who reaches it first, safely", opponent escape squares,
   capped item weights (Kowalczyk's piecewise terms). a1k0n: battlefront
   evaluation beat the prior version 12-1; Bosansky: evaluation quality
   decides search-vs-sampling.
6. **Sequentialised paranoid alpha-beta near the opponent, single-agent
   planning when far.** Shapeshifter and reCurse's winner use paranoid
   max-min; IDAPOS and Gorog branch the opponent only within a distance
   threshold. Add forced-move extensions and a quiescence trigger on
   imminent blasts.
7. **Long-horizon planner for the non-adversarial part: beam search with
   Zobrist dedup and per-position local beams.** Needed because bombs need
   10+ ticks of foresight. LB alone: 19.0% to 45.2% wins (but losses rose
   to 36.2%, so combine with 1-4).
8. **Time-discounted rewards ("patience") and an explicit anti-draw
   term.** gamma 0.9-0.98 on accumulated rewards (Agade, BlitzProg,
   Kowalczyk) makes the agent take items and attacks early instead of
   idling; RL and search agents drift to passivity otherwise.
9. **Tune evaluation weights from games, not by hand.** Shapeshifter's GA
   over tapered early/late weights; a1k0n's regression on 11.7k games.
   Our CMA-ES-on-many-cores plan matches this.
10. **Disciplined anytime control in Python.** Iterative deepening with
    last-completed-iteration answers, predicted-cost gating, deadline
    checks every N nodes, GC off during the move, TT and opponent plan
    reused across turns. Prevents the Stop-on-timeout failure, which is a
    guaranteed bad outcome.

Honourable mentions: root-only matrix-game solve with regret matching when
max-min and min-max disagree (Section 6.3); decoupled UCB1-Tuned if we ever
switch to MCTS; evaluation-time oscillation breaker (RHINE); several short
searches with voting under hidden power-up uncertainty (reCurse Summer 2024).

## 8. Gaps and open items

- Hypersonic 2016 #1 and #2 details rest on unrendered CodinGame blog
  snippets with contradictory depth figures.
- No Heidelberg tournament winner report found; the course results pages
  are offline.
- Asymptotic Labs Battlesnake postmortem could not be fetched (403).
- No Riddles.io Light Riders or Bomberland winner write-ups found.
- All Python budget figures (beam sizes, GC effect) are estimates to be
  measured on an i5-6400-class CPU.

# Agent design: council decision

Status as of 2026-12-05. Supersedes the "Decided" and "Next" sections of
`agent-research.md`. Evidence: `docs/research/*.md` (7 research tracks plus
completeness critic) and `docs/research/council/` (Codex rounds 1 to 3,
Claude tournament-lens and strength-lens rounds 1 and 2).

## How this was decided

- Research stopped when new searches stopped producing new sources: arXiv
  sweep plus a citation crawl (38 papers), about 60 GitHub repos triaged and
  196 playground forks checked, competition Docker images recovered, adjacent
  games (Hypersonic, Battlesnake, Tron) reviewed.
- Three independent council members (Codex, Claude "win the tournament",
  Claude "max strength") proposed designs, then critiqued each other's
  proposals. All three converged on the core below. Points still open are
  empirical and listed as experiments, not opinions.
- Certainty is bounded: no published work covers 11x11 1v1 fully observable
  Pommerman, and nothing has been measured on the i5-6400. The design is the
  best-supported starting point plus a gated plan to prove or refute each part.

## Design (converged)

### 1. State tracking

- Own state from the observation. Opponent ammo, blast strength and kick are
  hidden, so we infer them from board changes: pickups (remembered item cells
  the opponent now stands on), bombs first seen under the opponent, displaced
  bombs (kick), and the number of bombs it has on the board at once (lower
  bound on ammo). Until observed, assume pessimistic values for safety and
  expected values for offence (Gorog tracking, `gorog-and-fsmts-code.md`).
- Items are fixed at reset, 20 of 36 wood cells, hidden until the flame on
  the cell expires. Use an approximate posterior for remaining items; never
  read `env._items` (`learning-hybrid.md`, `codex-r2.md` section 1).
- Use our own turn counter, not `obs['step_count']` (it lags by one; games
  last 801 steps, `envs/v0.py:340-354`).
- Accept the tuple observation `check_submission.py` passes and always
  return a plain `int` (`local-rules-and-speed.md`).

### 2. Simulation

- Agent transitions use the framework `ForwardModel.step` on copied state
  objects. Measured: full joint depth-2 tree 7 to 19 ms median on M4 Pro
  (`claude-tournament-r2.md`, `claude-strength-r2.md`).
- Leaf survivability uses our own agent-free bomb and flame timeline
  (chains, wood blocking, flame life), cached per bomb set (at most about 60
  distinct bomb sets per tree).
- Hidden items are a belief, so rollouts from observations are not exact for
  item pickups; they are exact for movement, collisions, kicks, bombs,
  flames and deaths.
- A lean bitboard simulator is an optional later speedup, built only if extra
  depth is shown to pay, and only behind a differential test against
  `ForwardModel.step` (zero mismatches over at least 10^5 transitions).

### 3. Safety filter (hard, never traded away)

- Time-indexed BFS over (cell, time) with waiting allowed, on the exact bomb
  timeline, worst case over all opponent replies at the root, opponent body
  blocking spread with pessimism level k (start 3, Osogami).
- Actions sorted into safety tiers. Fallback ladder if nothing is safe:
  maximise survival chance; if death is certain, take the opponent with us
  (a double death is a draw, which beats a loss).
- Known holes to avoid (Borealis filter analysis, `github-sweep.md`): no
  waiting, static board, ignoring the opponent, non-chaining bomb overlap,
  collision bounce.

### 4. Decision layer

- Layer A, every turn: the full 6x6 joint action matrix, each cell scored by
  the leaf evaluator (2018 winner hakozakijunctions structure,
  `docker-agents.md`).
- Layer B, when agents can interact (wood-aware distance small, or a bomb or
  kick can affect either within two turns): full joint depth-2 search,
  completed root action by root action, keeping the last completed result.
  No sequential halving, no beam by default.
- Root rule, deterministic: score(a) = (1 - beta) * min_b Q[a,b]
  + beta * mean_b Q[a,b], beta tuned over {0.1, 0.35, 0.65}, start 0.1.
  Ties broken by a fixed progress preference. No sampling.
- Forced kill detected by the joint search is played immediately (the
  "kill certificate" must use exact joint replies, not an optimistic
  body-block shortcut: `claude-strength-r2.md`).

### 5. Evaluation

- Terminal: win +1, draw 0, loss -lambda, lambda tuned against simulated
  group advancement, start 0.6. Bug losses (self-kills, timeouts, crashes)
  must be zero regardless.
- Non-terminal, bounded: own survivability (worst case), opponent
  survivability (average), trap pressure (opponent safe area over reachable
  area, dead-end cells), wood-aware approach progress, useful wood clearing,
  item value with diminishing returns (kick first), never blasting exposed
  items, gear advantage, repetition penalty.
- Anti-draw: a step-based schedule (farm, hunt, pressure) that raises attack
  weights over time. Gorog's ring patrol is not used: fixed walls block the
  second ring on 98.9% of course boards (`completeness-critic.md`).
- Items are front-loaded: template games are short (median 113 to 267
  steps) and the tiebreak is our own total, so the opening is an item race.

### 5b. Opponent modelling

- None by default. An optional per-game rationality estimate (tau), used for
  offence only and never for safety, is a late gated experiment.

### 6. Time control

- Search stops at 250 ms, absolute return by 300 ms, clock checked inside
  the search, a legal fallback computed before any deepening, exceptions
  caught and answered with the fallback. Revisit only after measuring on
  x86 (estimated i5 slowdown 3.4x vs M4 Pro, UNVERIFIED).
- No torch, no threads, no multiprocessing at play time.

### 7. Offline tuning (M4 Pro, CPU)

- Initialise evaluation weights with a logistic fit on logged states,
  labels "own death / opponent death within 10 to 20 steps", visible features
  only.
- Then CMA-ES on at most 10 parameters (beta, lambda, pessimism k, a few
  evaluation weights, schedule thresholds), fitness = simulated 5-agent group
  stage P(1st) over paired boards and swapped seats against an opponent zoo
  (SimpleAgent, VerySimpleAgent, template MCTS at i5-equivalent budget,
  DQN, a never-moving statue, our own earlier versions).
- No neural network unless everything above plateaus and a 32x4 net wins an
  equal-wall-time A/B (`learning-hybrid.md`).

## Build stages (each gated by A/B before the next)

| Stage | Content | Gate |
|---|---|---|
| S0 | Harness: parallel paired-seed tournament runner, opponent zoo, group-stage simulator, move-time and RSS logging; port the 37 rule edge cases into `tests/` | Runs; reproduces known matchups |
| S1 | Tracker, bomb timeline, safety filter, BFS goal planner (safe item farmer) | 0 deaths in 1000 games vs statue; own-death rate at most 3% per zoo opponent; M4 max move time at most 70 ms |
| S2 | Layer A joint matrix + evaluator | Beats S1 on group P(1st) |
| S3 | Layer B depth 2 when close, forced kills | Cuts losses by 2 points or adds 3 points of wins vs S2 |
| S4 | Anti-draw schedule, kick attacks | Wins up without losses rising more than 1.5 points |
| S5 | Logistic init + CMA-ES tuning | Beats hand weights by 2 points on held-out boards |
| S6 | Optional: tau model, lean simulator, extra depth, net | Each must win its own equal-time A/B |

## Open experiments (decide by data, not argument)

1. Risk appetite at the root: beta in {0, 0.1, 0.35, 0.65} crossed with
   fixed safety tiers vs late relaxation (from step 300 to 650), 600 to 1000
   paired games per arm, ranked by simulated group P(1st) in three field
   mixes. This also fixes lambda.
2. Depth: Layer A alone vs A + B at equal wall time.
3. Pessimism level k in {2, 3, 4}.

## Questions for the tutors (ranked)

1. How is the 500 ms enforced (wall clock in the same process? does a late
   `act` keep running?) and is the 500 MB counted per agent or per process?
2. Games per pairing, seat assignment and swaps; exact environment and
   Python version on the server (801-step behaviour?).
3. How are groups ranked (points only? does a loss hurt beyond giving the
   rival a point?) and is "more than 10 power-ups" per game or total?
4. Are multiprocessing, threads, scipy allowed at play time? Is module-level
   state kept between games?
5. Rules on reusing ideas from public agents (Gorog MIT code, IBM bytecode
   study).

## Housekeeping

- Experiment scripts (37 rule edge cases, tree benchmark, group Monte Carlo,
  statue tests) live only in the session scratchpad
  `/private/tmp/claude-501/s/701272290349/scratchpad/` and can be wiped by a
  reboot. S0 ports the useful ones into `tests/` and a harness module.
- Recovered IBM bytecode and cloned repos are study-only material in the
  scratchpad; nothing from them is copied into the submission.

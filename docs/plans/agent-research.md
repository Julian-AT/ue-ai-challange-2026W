# Pommerman agent: research phase

> Superseded for design decisions by `agent-design.md` (council result).
> Correction: the Osogami 87.1% / 2.7% figure is over 6,000 games, not 22.5k
> (`docs/research/completeness-critic.md`).

Status as of 2026-12-05. Goal: the strongest possible agent for the JKU AI UE
challenge (WS 2026). Performance is the only objective; Round 1 deadline is
not a priority.

## Constraints (from AI_challenge_Manual.pdf and intro slides)

- 1v1 FFA, 11x11, fully observable, simultaneous moves, 800 step cap.
- Score: a point only if the opponent dies. Draw = 0 for both. Tiebreak =
  power-ups collected. Round 1 bonus goal: more than 10 power-ups (per game or
  total is unclear, ask in #challenge).
- 500 ms per move (timeout = Stop), 500 MB RAM (exceed = loss), CPU only,
  Intel i5-6400. Packages: requirements.txt + torch 2.5.1 CPU. No compiled
  extensions. Submission zip <= 20 MB plus description.txt.
- Interview at the end is mandatory: we must be able to explain everything.

## Measured locally (Apple M4 Pro, conda env `pommerman_student`)

| Measurement | Result |
|---|---|
| `ForwardModel.step` + lean state copy, mid-game (3 bombs) | 24 us |
| Same, implied steps in a 300 ms budget | ~12.7k on M4 Pro; estimate 3-5k on i5-6400 (unverified) |
| SimpleAgent vs SimpleAgent, 40 games | 18 / 17 / 5 draws, avg 266 steps |
| very_simple_agent vs SimpleAgent, 40 games | 11 wins / 29 losses |
| template MCTS vs SimpleAgent, 6 games | 3 / 3; max move time 484 ms on M4 Pro, so it will time out on the i5 |
| RSS after importing pommerman | 126 MB |
| RSS after torch + 8x64 conv net | 264 MB |
| 8x64 conv forward, 1 thread | 0.43 ms |

Takeaway: the literature's "Python forward model is too slow" (1 ms/step,
6.8 s per 100 MCTS iterations) comes from deepcopy and env get/set overhead,
not from the step itself. With lean copies, thousands of simulated steps per
move are affordable. A small torch net also fits in RAM and time.

## Literature findings

- Search beats learning. NeurIPS 2018 team: 1 hakozakijunctions, 2 eisenach,
  3 dypm, all search. Top 3 search teams won 87.1% and lost 2.7% against the
  two best RL teams over 22.5k games (Osogami & Takahashi,
  https://arxiv.org/abs/1902.10870). NeurIPS 2019 winner: Gorog's C++
  max-min search (https://github.com/gorogm/pommerman_cpp, MIT).
- Best pure RL (PPO, curriculum, population self-play, ~200M steps,
  https://arxiv.org/abs/2407.00662): 98.85% vs SimpleAgent but 30% vs dypm,
  5% vs hakozaki, 4% vs gorogm.
- Osogami pessimistic scenarios: depth-1 tree, then one deterministic
  10+ step scenario where opponents spread to every cell they could reach.
  Score = own survivability / opponent survivability. Raising the pessimism level
  took win rate from 36.9% to 77.8% vs the non-pessimistic version. dypm was
  single-threaded Python at 100 ms.
- Gorog frankfurt (code read by research agent): exhaustive max-min over joint
  moves, score = min + 0.1 * avg, opponent branched only when near, depth
  6 minus branched agents, leaf = tick bombs 10 steps, death -10, kill +3,
  discount 0.98, item weights (kick 0.7, ammo 0.6, range 0.4), dead-end map.
- Safety filter: Gao et al. MinEvadeStep, exact under full observability,
  ~O(121) (https://arxiv.org/abs/1907.11788). Without it PPO had 0% success.
  Reference code: BorealisAI/pommerman-baseline action_prune.py
  (CC BY-NC-SA, read only).
- Zhou et al. hybrid agent: trap score = 1 - opponent safe area / reachable
  area; flat Monte Carlo beat full MCTS under a slow simulator
  (https://par.nsf.gov/servlets/purl/10132605).
- Simultaneous-move MCTS: decoupled UCT is the best performer empirically
  (Tak, Lanctot, Winands 2014). Hypersonic (fully observable Bomberman, #1 of
  2300): beam search with opponent prediction and survival pruning beat MCTS
  96.6% in 1v1 (https://arxiv.org/abs/2203.09608).
- AlphaZero-style (Weil, Czech et al. 2023, https://arxiv.org/abs/2305.13206,
  PommerLearn GPL-3.0): SL warm start + MCTS gets 0.78-0.94 vs SimpleAgent in
  FFA. RL and self-play drift to passivity (idling, many ties). Draws are 0
  for us, so value targets must rank draws well below wins.
- Recurring failure modes: never bombing, passive draws, overfitting to
  SimpleAgent's diagonal-block weakness, forgetting basics during RL.
- No published work in our exact setting (1v1, 11x11, fully observable).
- No JAX or GPU Pommerman simulator exists. Closest: qqt-gpu-sim (MIT,
  different rules).

## Prior JKU work

- rainbows.cp.jku.at is down outside live tournaments; no past results
  archived.
- Shlok-Nahar/pommerman-challenge (WS2025): template MCTS + safety map,
  placed about 5th of 14 in round 3. That is the mid-field level.
- theMoro/pommerman (WS2021): AlphaZero-style net + MCTS, no placement.
- Template flaws: MCTS `choose()` maximises over joint action pairs, which
  assumes a cooperative opponent; game_state.py guesses ammo=2, flame life 2
  and ignores kicked bombs.
- All student repos are unlicensed: study only.

## Decided

- Design target: search-based agent with exact state tracking and an exact
  safety filter, shallow max-min / pessimistic evaluation, anti-draw
  incentives. Learning is layered on top only where A/B matches show gains.
- Port ideas, not code. Everything must be explainable in the interview.

## Open

- How many CPU cores does the GPU box have? Game simulation, not GPU, is the
  training bottleneck for tuning and data generation.
- Ask tutors: is multiprocessing allowed at play time; is torch import
  memory counted against 500 MB; rules on porting ideas from public agents;
  ">10 power-ups" per game or total.
- Group number.
- i5-6400 slowdown factor vs M4 Pro is estimated, not measured.

## Next (proposed)

1. Foundation: lean simulator verified against `forward_model.py` by
   randomized differential tests; exact state tracker (opponent ammo, range,
   kick from observation history; flame life; moving bombs); parallel
   tournament harness reporting W/L/D, items, p99 move time; opponent zoo.
2. Search agent v1: safety filter, iterative-deepening max-min with
   pessimistic leaf evaluation, trap score, 300 ms budget, anti-draw terms.
3. Tuning: league self-play plus CMA-ES over evaluation weights on many cores.
4. GPU: expert iteration. Deep offline search labels, then a small
   policy/value/opponent-model net as leaf evaluator and move ordering. Keep
   only if it wins A/B matches.

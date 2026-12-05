# group187 build state

Design: `agent-design.md`. Approved build plan (stages S0 to S6, gates):
`~/.claude/plans/ok-just-build-it-zippy-hummingbird-of-5be349da-ddb0-4113-b5dc-01429865296b.md`.
Branch `feat/group187-agent`, not pushed.

## Done

- S0 complete (commits `7c27d55`, `e401c6a`).
  - Tooling: `pyproject.toml` (ruff, pyright standard, pytest), `Makefile`
    (`fmt lint typecheck test test-slow check stress submission`), root
    `.gitignore`. Dev-only tools in conda env `pommerman_student`: pytest,
    ruff, pyright, cma.
  - Course example agents installed editable into the env (`pip install -e`
    of `very_simple_agent`, `heuristic_agent`, `learning_agent`). Pyright
    finds them through `extraPaths`, since editable import hooks are opaque
    to it.
  - `group187/` from the course script. Skeleton agent still random; takes an
    optional `time_scale` keyword (tournament calls `Group187Agent()`).
  - `tests/test_engine_rules.py`: 40 characterization tests of
    `ForwardModel.step` (all 37 research edge cases).
  - `arena/`: `zoo` (simple, vsa, mcts with budget, dqn without
    `pkg_resources`, statue, random, group187, `snap:<tag>`), `match`
    (seeded game, scaled move limit, late move becomes Stop), `runner`
    (seat-swapped pairs, JSONL in `arena/results/`), `stats` (Wilson CI),
    `groupsim` (bootstrap P(1st), item tiebreak), `snapshot`, `stress`
    (max move time, overruns, peak RSS), `package` (zip + description).

## S0 gate results (M4, time_scale 1 unless noted)

| Match | n | Win | Loss | Draw (801) | Both dead | Items/game |
|---|---|---|---|---|---|---|
| vsa vs statue | 400 | 35.5% | 61.3% [56.4, 65.9] | 0% | 3.3% | 7.97 |
| simple vs statue | 400 | 48.2% | 43.5% [38.7, 48.4] | 2.0% | 6.2% | 8.68 |
| mcts vs statue, scale 3.4 | 24 | 41.7% [24.5, 61.2] | 16.7% | 41.7% | 0% | 4.33 |
| dqn vs statue | 20 | 0% | 0% | 100% | 0% | 0.00 |

Matches research (VSA loses 62%, SimpleAgent 38% at n=100, MCTS 13/24).
Template MCTS at the i5 budget overran the scaled limit 16 times in 24
games (budget 132 ms plus overhead vs 147 ms limit): correct emulation.
The DQN template is degenerate (never moves usefully, all draws).

## Decisions made in S0

- Python 3.10 target for everything (server Python unknown).
- Moodle upload: zip of the whole `group187/` folder (setup.py + package)
  plus a separate `description.txt`, at most 20 MB. Packager expects the
  description at `docs/submission/description.txt`.
- The manual's tree also shows an outer `groupXXX/__init__.py`; the course
  script does not create one. Left as generated (ask tutor if unsure).

## S1 to S4 (done)

Agent modules in `group187/group187/`: `obs`, `tracker`, `sim`, `timeline`,
`safety`, `planner`, `search`, `params`, `bits`, agent entry. Tests:
engine rules, sim/timeline differential vs engine (0 mismatches),
survivability vs brute-force oracle (exact), tracker vs truth, Layer B vs
unpruned minimax, submission contract.

| Version | vs simple | vs mcts (i5) | vs vsa | vs statue | own deaths |
|---|---|---|---|---|---|
| S1 (farmer, n=400/200/400/1000) | 60.3% win | 88.0% | 99.3% | 64.3% | <= 1% |
| S3 (attack + depth 2, n=400/200/200) | 92.2% | 99.5% | 100% | - | <= 1.5% |
| S2 only (S3 without Layer B) | 88.5% | - | - | - | 4.3% vs simple |

Against careful copies of itself nearly every game is a draw (S3 vs S1:
5% win, 0.5% loss, 94% draw). Traces showed deadlocks, fixed in S4:
room-margin term outweighed goal progress (now a tie-breaker), approach
targets were a resting place (now only when farming is exhausted or after
step 400, with doubled trap pressure), deterministic agents bounced off
the same cell forever (a move that bounced twice is avoided), trap cap 250
hid real survivability (now 600), and unseen-pickup upper bounds inflated
opponent strength (simulation now uses expected values).

Timing: idle M4 max move 28 ms (about 97 ms on the i5 estimate), RSS 106 MB.
Profile: `ForwardModel.step` is about half the time (30 us/call, enum
overhead); a lean exact simulator is the main speed lever (S6).

## S4 to S6 (done)

All at time_scale 3.4 (i5 emulation), seat-swapped paired seeds.

| Version | vs simple | vs mcts | vs vsa | vs S3: win / loss / both dead |
|---|---|---|---|---|
| S4 (anti-draw, n=400/200/100/400) | 99.0% | 99.0% | 97% | 10.5% / 6.5% / 2.8% |
| S5 (lean sim + depth 4, n=400/100/100/400) | 100% | 100% | 99% | 9.5% / 2.0% / 0.3% |

- Lean simulator `fastsim.py`: exact port of `ForwardModel.step`, 4.8 us
  vs 21.4 us per step; differential test 0 mismatches over more than 10^5
  fuzzed transitions (kicks, rolling bombs, chains). Decisions identical to
  S4 on 3490 replayed positions.
- Loss analysis S4 vs S3 (seeds 22, 59, 135, 170, 43): we stepped into a
  pocket or bombed next to the opponent; depth 2 rated it fully safe; the
  opponent closed it 3 to 4 plies later (seed 22: bomb, step away, kick it
  into our exit). Fix: iterative deepening to depth 4 in contact, capped
  paranoid alpha-beta, tiers compared from the deepest level down.
- Head to head S5 vs S4: 13.0% win, 5.8% loss, 2.5% both dead.
- S6: depth d+1 only starts if 6x the previous iteration still fits before
  the soft deadline (one 221 ms move under 10-way parallel load in S5).
  Idle stress: max 73.7 ms of 147 ms scaled, 0 overruns, 133 MB.
- Items vs S3 are behind (6.6 vs 8.9 per game); the course tiebreak is
  total items over all games, so the tuner's item weight went 0.05 -> 0.15
  and `bomb_spot_discount` and `gamma` joined the search space.

## Next

Round 1 package built from S6 (`7a3e319`): `make submission` passes
`check_submission`, zip 18 KB, a clean install from the zip into a cloned
env wins 6/6 vs SimpleAgent. Upload is the user's call.

Overnight (started 2026-12-05 23:01): CMA-ES run `t2`
(`python -m arena.tune --base snap:s6 --run t2 --generations 25 --popsize
10 --pairs 8 --field simple=2,vsa=1,snap:s3=2,snap:s5=2,snap:s1=1`),
about 36 min per generation, checkpoint `arena/results/tune/t2/es.pkl`,
resumable by rerunning the same command. The S5/S6 suite spikes (221 ms)
were machine-wide load bursts: they cluster in two seed windows where the
opponent snapshots spiked too; 190k instrumented loaded moves had none
over 80 ms.

Morning, after about 13 generations:
1. Stop the tuner; read `es.result.xfavorite` from the checkpoint
   (`overrides(list(x))`) plus the best logged candidates of the last
   generations.
2. Confirmation suite on held-out seeds for each candidate:
   `python -m arena.suite 'snap:s6@{...}' --vs snap:s6=150,snap:s5=150,
   snap:s3=150,simple=100,vsa=50,mcts=25`.
3. Adopt as new `Params` defaults only if it beats S6 head to head and
   loses nothing against the zoo; then rebuild the zip and rerun checks.

### Reference recipes (scratchpad copies are volatile)

Survivability (dypm style, 13x13 padded int bitboards, bit = r*13 + c with
a rigid border, `nb(x) = x<<1 | x>>1 | x<<13 | x>>13`, horizon T = 12):
1. Opponent spread: `s_0 = opp`; for t <= k, `s_t = (s | nb(s)) & ~O_t & ~L_t`;
   for t > k, `s_t = s_{t-1}`.
2. Own forward reach: `r_t = (r | nb(r)) & ~O_t & ~L_t & ~s_t`; 0 if empty
   at any t.
3. Backward prune from `a = r_T`: `a = r_t & (a | nb(a))` for t = T-1..0,
   summing popcounts. Score = total. 8.2 us per call on M4.
   `O_t` = obstacles at t (rigid, wood still standing, bombs), `L_t` =
   lethal cells at t from the timeline.

Lean state copy (14 to 24 us per FM step + copy on M4): new `Bomber` via
`__new__` and `__dict__.update`, map old id to new; bombs the same with
`bomber` re-pointed through that map; flames rebuilt with position and life;
`board.copy()`; `dict(items)`. Never `deepcopy` env agents (BaseAgent
`__getattr__` recursion).

## Open

- Tutor questions in `agent-design.md` (timeout enforcement, memory scope,
  seats, ranking, item goal per game or total, threads).
- Real i5 factor (3.4 is an estimate); measure on native x86 if possible.

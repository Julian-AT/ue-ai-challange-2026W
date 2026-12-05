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

## Next: S1 (safe item farmer)

Modules per the plan: `params.py`, `obs.py`, `tracker.py`, `timeline.py`,
`safety.py`, `planner.py`, `sim.py` (S2 uses it), agent entry.
Points adopted from the file-level plan review:

- Package imports relative only; test parses modules with `ast` and rejects
  `group187`, `arena`, `torch`, `threading`, `multiprocessing` imports.
- `act`: own step counter (not `obs['step_count']`), static fallback first,
  top-level guard returns it, `strict` param re-raises in tests, `gc.disable()`
  during `act`, always `int`. Tuple obs: pick element whose board holds our id.
- Simulation state: raw `characters.Bomber` objects, `Flame(pos, flame_life - 1)`,
  `moving_direction` as `constants.Action`, `items={}` always, bombs read
  from the bomb maps (board hides a bomb under an agent), bomb owners
  re-pointed to cloned agents so ammo returns.
- Tests to write: timeline vs `ForwardModel.step` with agents removed (0
  mismatches, 2k fast / 200k slow fuzz); survivability vs an independent
  set-based BFS (exact) and vs an own-move DFS over FM (0 optimistic);
  tracker vs env truth (upper bounds never below truth); sim rebuild from
  obs with true stats then one step equals next obs except reveal cells;
  submission contract (check_submission, tuple obs, dead opponent, int).
- Gate S1: 0 deaths in 1000 statue games; own deaths <= 3% per zoo
  opponent; M4 max move <= 70 ms; median items > 10 vs statue; 0 overruns
  and errors at scale 3.4; RSS < 300 MB.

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

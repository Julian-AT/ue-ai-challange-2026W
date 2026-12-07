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

S7 = S6 with the CMA-ES `t2` weights as `Params` defaults. Run `t2`
(2026-12-05 23:01 to 2026-12-06 07:04, 13 generations of 10, 8 pairs per
field unit) was noisy: population mean fitness 0.52 to 0.55, no clear
best single candidate. Confirmation on held-out seeds (bases 500000 and
600000, time scale 3.4):

| Candidate | vs S6 (win/loss) | vs S5 | vs S3 | simple | vsa | mcts |
|---|---|---|---|---|---|---|
| CMA mean (adopted) | 78/43 of 900 | 8.0/4.5% | 50/7 of 500 | 99.5% (200) | 100% (100) | 100% (50) |
| best of gen 10 | 5.0/9.7% (300) | 3.5/7.5% | 7.5/3.5% | 99.5% | 100% | 100% |

Adopted values changed: theta 26 -> 42, beta 0.1 -> 0.1389, goal_scale
0.02 -> 0.0187, gamma 0.9 -> 0.824, bomb_spot_discount 0.6 -> 0.2481,
forced_kill_value 0.8 -> 0.5207, trap_weight 0.1 -> 0.0416, kill_value
0.5 -> 0.3495, approach_value 0.15 -> 0.2915, hunt_start 400 -> 521,
hunt_trap_boost 2.0 -> 3.9972 (k_defend 3, k_attack 1 unchanged).
Items per game rose (vs S6 8.2 to 7.8; vs simple 8.7) but S3 still
collects more (8.9 vs 7.4). The gen-10 candidate collected far more items
(10.9 vs simple) but lost head to head, so item greed costs safety.

Round 1 package rebuilt from S7: `make submission` passes
`check_submission`, zip 18 KB; stress max 73.7 ms of 147 ms scaled,
0 overruns, 134 MB. Upload is the user's call.

Ideas not done: Gorog-port sparring partner; deeper kill search (depth 3
to 4, kick attacks); item collection without the safety cost; less
pessimism against weak opponents; real i5 timing; speed for depth 5; a
longer tuning run with more pairs per candidate (noise dominated `t2`).

## Campaign, web arena, paper (plan approved 2026-12-06)

Plan: experiment campaign B1 to B8, arena web UI, paper (same plan file).

Done:
- Phase A: recording (`play_game(record=True)`, one action digit per step
  and seat), `arena/replay.py`, `arena/ratings.py` (Bradley-Terry on an
  Elo scale, simple = 1000, bootstrap CI), registry `arena/experiments.py`,
  exporter `arena/export.py` (writes `web/public/data/`), campaign runner
  `python -m arena.campaign <id>`, round robin `arena/roundrobin.py`.
- `arena/live.py`: steppable game loop shared by the arena and the browser.
  Our agent explains its move with `Params(notes=True)` (tiers per depth,
  value, kill per action); only the live package has it, not `snap:s7`.
- Sparring partner frankfurt (Gorog, NeurIPS 2019 winner): built by
  `arena/frankfurt_build.sh` into `build/frankfurt/` (gitignored), ctypes
  wrapper `arena/frankfurt.py`, 1v1 passed as a team game with dead mates.
  It beats simple 93% (n=60); S7 vs frankfurt 63% won, 10% lost (n=30),
  the only opponent that beats S7 regularly.
- Web (`web/`, Bun, Biome, Next 16 static export, Vitest): home,
  leaderboard, head to head, experiments, agent pages, about (AI
  disclosure), arena viewer. `bun run check` passes, 22 static pages.
  Viewer: Pyodide 314.0.8 from jsDelivr in `public/arena-worker.mjs`,
  code from `public/py/bundle.zip` (`python -m arena.webbundle`,
  gitignored, needs torch for the DQN weights). Checked in headless Chrome:
  live S7 vs simple to the end, recorded replay of 801 steps ends as
  recorded; Node check: worker replays equal CPython frames.
- Pyodide boards differ from CPython for the same seed (set order with
  32-bit hashes); replays carry CPython's start board and items
  (`live.set_start`).

- Paper `paper/` (Tectonic, `make paper`): 7 pages, disclosure box on
  page 1, numbers and tables from `arena/paper_tex.py` (n/a where no data).
  References checked against arXiv and Crossref.

Done in the second pass (2026-12-06, plan "finish every experiment,
rebuild the web UI to artificialanalysis.ai fidelity"):
- Web rebuilt in AA's style (`620a6ce`): AA's fonts (downloaded from their
  site at the user's request, gitignored in `web/src/fonts/`; replace with
  the purchased files, a fresh clone cannot build without them), AA colour
  tokens in `globals.css`, shadcn (radix-nova) components, Recharts charts
  with tooltips, hover dimming, intervals, picker, table view, PNG, full
  screen; Cmd+K palette; tile row with changelog; scroll-spy side nav.
  New deps: recharts, cmdk, vaul, radix-ui. `bun run check` parts all pass;
  checked in headless Chrome: Cmd+K navigates, picker filters, tooltips,
  live game and `?pair=` replay run to the end, 390 px and dark mode.
- B5 code (`1372ce3`): `Params.kill_depth` (default 2 = unchanged), AND-OR
  proof in `Searcher._prove_deeper`, brute-force test in
  `tests/test_layer_b.py`. Depth-3-only kills are rare: 1 in 312 contact
  positions of simple vs simple. Snapshot `x7` regenerated from the package
  (only difference was this change).
- B9 (`f4242a9`): `arena/resources.py`, `make resources`: per agent p50,
  p99, max move time and peak RSS (own process vs SimpleAgent). Export adds
  `peakRssMb` and `medianMoveMs`; leaderboard shows them once present.
- B6 registered (`b6-depth5`: max_depth 5 vs 4, the time guard decides).
- Export dates each experiment from its newest result file; `make paper`
  fails while any generated number is n/a.

More opponents (user request, 2026-12-06), past competition winners:
- eisenach (`c03df44`; Gorog, 2nd NeurIPS 2018): native, built by
  `arena/eisenach_build.sh` from `gorogm/pommerman_cpp` at `acd0c27` (MIT,
  the source of the 2018 image) into `build/eisenach/`.
- hakozaki (`7122185`; IBM, 1st NeurIPS 2018): the official
  `multiagentlearning/*` images return 401 (taken down); only
  `takumaynd/hakozakijunctions-notest` (2019 re-upload) exists. Runs in
  Docker Desktop under Rosetta (amd64), one reused container per worker,
  1v1 shown as a team game, exempt from the move limit (`exempt_from_limit`
  in `LiveGame`): its search does fixed work and takes about 180 ms per
  move emulated. Not in B9 (memory is in the container). Docker Desktop
  must be running for its games.
- jasek (`a36478c`; Paul Jasek, 2nd NeurIPS 2019 team radio): IMPALA +
  PBT, TF 1.14. `arena/jasek_build.sh` builds local image `g187/jasek` from
  the author's repo (3bfb69e, no licence: weights stay in gitignored
  `build/`) with the LFS weights fetched by URL and 2019 deps pinned. Fits
  the move limit under Rosetta (p99 about 4 ms), so not exempt.
  Hakozaki and Jasek share `arena/docker_agent.py` (one container pool per
  image per worker; a dead container is dropped). Exempt agents still count
  overruns; only the Stop replacement is skipped.
- Not available anywhere: dypm (IBM, 3rd 2018), navocado (learning 1st),
  skynet955 (only its action filter is public, no weights), Yifan Zhang
  (3rd 2019, no code found). PommerLearn needs TensorRT (NVIDIA only).
- After the Docker round robin: check its first results for hakozaki/jasek
  errors, `docker stats` memory, and S7's overruns in games against Docker
  agents vs native games (VM load could cost S7 moves).

Done on 2026-12-06 (results in `arena/results/`, not in git; findings in
`arena/experiments.py`): B2 ablations (reference: only the joint search
pays), B4 far farming (adopted into the S8 candidate: bomb spots 0.8, more
items, net unchanged; commit 5e6ef33), B3 CPU speed (reference: no overruns
even 8x slower), round robin with frankfurt and eisenach (S7 52/4 and 58/0
W/L), B5 kill depth (rejected), B9 resources, B6 depth 5 (rejected).

Done on 2026-12-07:
- `t3` finished (8 generations, fitness flat at 0.71 to 0.75 per generation).
  The first gate run was SIGKILLed from outside at 10:27 (no jetsam entry; a
  foreground smoke run worked), rerun 13:18 to 13:58.
- S8 gate (seed base 3,500,000; x7 = S7 control on the same seeds):
  x8 equal to S7 in net result against S7, frankfurt, simple and eisenach,
  0.3 to 1.2 more items per game (10.1 vs simple). Own deaths vs frankfurt
  11 vs 8 of 100 (both dead 9 vs 4), within noise; the user accepted that.
  The t3 mean had fewer items and 3 overruns vs eisenach: rejected.
- S8 = x8 adopted (`694c4f5`): snapshot `s8`, `b8-tuning` in the registry,
  description updated. `make submission` + `check_submission` pass, stress
  max 73.8 ms of 147 ms, 0 overruns, 135 MB. `dist/` holds S8; the S7
  package is kept as `dist/group187-s7.zip` and `dist/description-s7.txt`.
  Round 1 upload is the user's step.
- `running`/`planned` removed from `DECISIONS` (`9b3208b`); paper macros
  for S8 head to head (`500ca1d`).

Draw analysis (2026-12-07 17:00, scripts in the session scratchpad, not
kept): in S8's draws against frankfurt and eisenach it is within 3 cells for
81 to 89% of steps after 400, bombs more than the opponent and ends with
better stats. Replaying 12,030 late positions of 30 draws (99.9% of moves
reproduced): only 5.6% offer a pressure move (half or more of the
opponent's replies lose); S8 takes it in 89% of them. Beta/k_defend could
change at most about 11% of those, which is why t3 and B2 found nothing.
The limit is positional: S8 rarely builds positions where escapes run out.

New switch `territory_weight` (`f0ab7b7`, default 0 = S8): in contact, add
weight x our share of the cells each agent reaches first (`safety.territory`).
No measurable move-time cost (max 73.7 ms either way; the guard caps it).
Snapshot `x9` = package at `f0ab7b7`.

Done on 2026-12-07 evening (nothing running; all arena jobs finished):
- Round robin final: 14,400 games, 0 error games. 28 hakozaki games failed
  with HTTP 500 mid-game (then stood still); they were split into
  `b1_matrix_errors.jsonl` and replayed on the same seeds (`queue6b.sh`).
  S7 1,540, S8 1,531 (equal within CI), hakozaki 1,448, frankfurt 1,421,
  eisenach 1,392, jasek 1,229. S8 vs frankfurt 44/4, eisenach 40/4,
  hakozaki 14/2, jasek 82/0 (% won/lost of 100).
- Paper macros now cover hakozaki and jasek head to head (`40ab68a`);
  results and limitations updated (`52c4402`).
- B10 gate (seed base 3,600,000, `arena/results/b10/`, paired against
  `snap:x9` = S8 behaviour): territory 0.15 and 0.5, bomb spots 0.8 in
  contact, hunt_start 300. None beats the control against frankfurt or
  eisenach; territory costs about 2 items per game and at 0.5 nets -0.105
  vs eisenach (paired 95% interval -0.20 to -0.01). All rejected as one
  experiment `b10-close-combat` (`d91f470`); paper paragraph and table
  (`0833a55`). The territory switch stays in the code at 0.
  The control netted +0.53 vs eisenach on these seeds, so the round robin's
  S7/S8 gap vs eisenach (58% vs 40% won) is read as noise.
- S8 added to B9 resources (p50 1.3 ms, p99 52 ms, max 75 ms, 129 MB).
- Checks: `make check` 124 passed, `bun run check` (21 tests, build) passed,
  `make paper` builds with no n/a. Browser: leaderboard shows 17 agents
  and S8's resources; B10 is in the served experiments data.
- Submission unchanged: `dist/` = S8. Round 1 upload is the user's step.

Next (no running jobs):
- Round 2 / final (dates tba): `make stress`, `make submission`, upload.
  Change the agent only through a gate against S8 on held-out seeds.
- `make test-slow` 6 passed; `make web-bundle` rebuilt. About page lists all
  four past competition agents and the S8 submission; B10 checked in the
  browser.
- Ideas not tried: positional play that builds traps (the draw analysis
  says escapes rarely run out), opponent modelling per opponent.

Done on 2026-12-07 late evening:
- Submission zip now holds the agent, `description.txt` and `paper.pdf`
  (`arena/package.py`); description has the benchmark site, the repo link
  and the AI disclosure. Stress on the shipped code: max 73.7 ms, 0
  overruns, 129 MB.
- Paper in the NIPS 2017 layout with three TikZ/pgfplots figures, revised
  after a review council (Codex gpt-6-luna, Opus, Sonnet; independent
  reviews, anonymous cross-ranking, chairman synthesis, final Codex check).
- Site deployed to Vercel at bench.julianschmidt.cv (prebuilt locally,
  since the fonts and the Pyodide bundle are not in git).
- Site polish (PR #4): top-rounded bars (4 px, artificialanalysis.ai
  geometry, `web/src/lib/bar-path.ts`), static Arena tile, JKU mark in
  header and icons, metadata in `web/src/lib/site.ts` (canonical, Open
  Graph, theme color #8842fd, JSON-LD), sitemap, robots, manifest. The
  Arena rating charts open with fewer bars (home card 8, panel 10).
- Deploy: from `web/`, `vercel build --prod && vercel deploy --prebuilt
  --prod` (project g187-arena; framework nextjs, Node 24.x). If `next
  build` panics in Turbopack, move the stale `.next` cache aside.
- `web/public/og.png` is a headless Chrome capture of the home hero
  (header and news removed, 1440x756 at 2x, scaled to 1200x630). Recapture
  it when the ratings change.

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

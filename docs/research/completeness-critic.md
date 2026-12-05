# Completeness critic: what the research still misses

Date: 2026-12-05. Role: adversarial review of `docs/plans/agent-research.md`
and every report in `docs/research/` (arxiv-sweep, gorog-and-fsmts-code,
docker-agents, github-sweep, adjacent-games, local-rules-and-speed,
learning-hybrid, council/codex-r1-blind). Short names below: PLAN, ARX,
GOR, DOCK, GH, ADJ, LOC, LRN, CODEX.

Conventions: `FW/` = `pommerman_students/pommerman/`. "Checked" means I
read the primary source or ran code in this session. UNVERIFIED marks
claims I could not confirm. Scratch material under
`/private/tmp/claude-501/s/701272290349/scratchpad/` was read only (never
executed); my one script lives in `.../scratchpad/critic/ring.py` and only
imports the course framework.

## 0. Five findings that should change the plan

1. **The tournament plays 1 to 2 games per pairing, in small groups.**
   Not in any report. The only public JKU result table (WS2025, Shlok
   README, self-reported) lists group stages of 4 to 6 agents with 4, 5, 3,
   4, 2 and 10 games per stage, i.e. one game per opponent in early stages
   and two in the final stage
   (`.../research/github-sweep/Shlok/README.md`, "Other stats" table).
   The manual confirms the round-robin or group format with knockout
   propagation (`AI_challenge_Manual.pdf` p. 8, "round tournament, or ...
   split the field into groups"). Consequences: a single suicide or timeout
   can eliminate us from a group; variance per pairing is huge, so
   robustness (zero self-kills, zero timeouts) is worth more than a few
   points of average win rate; ties on points are frequent, so the item
   tiebreak decides placements (Shlok: 54 items in 10 games in the final
   stage). Every A/B criterion in LRN section 9 and CODEX "Risks" should
   weight loss rate and worst-case behaviour more than mean win rate.
2. **The agent is constructed fresh before every game.** Manual p. 5:
   "before every game, your agent ... is instantiated by calling the
   constructor". This answers LRN section 4's open question in the negative
   for instance state: no cross-game opponent memory through `self`.
   Module-level state might survive if the harness reuses the process
   (UNVERIFIED, ask). Online opponent modelling must work within one game
   of at most 801 steps.
3. **Gorog's "patrol the second ring" anti-draw tactic does not transfer.**
   ARX 2 and 9 recommend it from the OSF write-up. Görög relies on "the
   second row from the edge is never blocked by fixed walls" (OSF preprint,
   `arxiv-sweep/txt2/osf_gorog2019.txt:182-183`). That holds only for the
   4-agent board, where `make_board` lays wood lanes and removes those
   cells from wall placement (`FW/utility.py:122-134`). With 2 agents,
   rigid walls may go anywhere off the diagonal. Measured over 2000
   course boards: 1977/2000 (98.9%) have at least one rigid wall on the
   second-row ring, mean 7.4 rigid cells on it (`critic/ring.py`). Görög
   also writes that his anti-deadlock rules "doesn't necessarily make the
   agent stronger" and that the 5-10x draw reduction is "according to other
   strong agents" (`osf_gorog2019.txt:172-173`); ARX quotes the 5-10x
   without that caveat.
4. **The "pessimism causes draws" lesson is weaker than ARX states.**
   ARX finding 2 cites Weil et al. Table 3 (SP-MCTS SL 0.78 W vs TP-MCTS SL
   0.66 W). The same paper's Table 2 shows the opposite: against SimpleCpp
   with 1000 simulations, TP-MCTS SL wins 0.91 vs SP-MCTS SL 0.78
   (`arxiv-sweep/txt2/kye_2305.13206.txt:684-719`, text at `:536-545`).
   Table 3 differs in three ways at once (Python env, 250 instead of 1000
   simulations, opponent-model mismatch), and all of it is 4-player FFA
   with partial observability (`:35`, `:408-414`). Osogami's own data shows
   pessimism 0 to 3 raised wins from 36.9% to 77.8%; only 3 to 4 traded
   0.9 points of losses for 5.6 points of ties
   (`osogami_1902.10870.txt:593-600`). Correct reading: moderate pessimism
   helps a lot, extreme pessimism costs wins. Tune, do not avoid.
5. **The i5 slowdown is probably at the high end of the estimates.**
   Geekbench 6 single core: i5-6400 about 1130
   ([Geekbench browser](https://browser.geekbench.com/processors/intel-core-i5-6400),
   [CPU Monkey](https://www.cpu-monkey.com/en/benchmark-intel_core_i5_6400-geekbench_6_single_core)),
   M4 Pro about 3800 to 4000 (user uploads on browser.geekbench.com, e.g.
   [3999](https://browser.geekbench.com/v6/cpu/15358503)). Ratio about 3.4x,
   versus PassMark 2.3x used by LOC 5.4. Both are synthetic; neither is
   CPython. Plan with 3.5x, not 3x, until measured (UNVERIFIED). LOC's
   "30k nodes on M4" then means about 8.5k on the i5, and the template-style
   450 ms loop will overrun.

## 1. What is still missing

### 1.1 Search modalities not run

| Modality | Status | Why it matters |
|---|---|---|
| Wayback Machine for `rainbows.cp.jku.at` | Tried, Internet Archive "Temporarily Offline" (CDX query, 2026-12-05). Live site returns nothing. | Past JKU brackets, replays, and winners' descriptions would tell us what wins locally. Retry later. |
| Course chat `#challenge` / Moodle forum | Not accessible to agents | Tutors may have answered timeout, seat and memory questions already |
| Non-English sources (Zhihu, CSDN, Qiita, Japanese IBM blog posts) | Not run | Tencent, Chinese NeurIPS 2019 teams and the IBM team published informally |
| NeurIPS 2019 finalists other than Görög | Not run | Görög mentions a finalist with 43.6% ties; who were 2nd and 3rd, and what did they do? |
| Context7 / current docs for torch 2.5 threading | LRN cites docs.pytorch.org 2.5 directly; Context7 not used (CODEX notes it was not exposed) | Low impact |
| Measurement on x86 at all | None. Every latency and RSS number is from macOS arm64 | Memory (torch RSS on Linux x86) and speed are both hard constraints |
| Running the hakozaki container | Deliberately not done (needs approval) | Only available strong sparring partner |
| Springer chapter "Pommerman & NeurIPS 2018" | Closed access (ARX 10) | Only source for eisenach "depth 2"; Osogami also cites it (`osogami_1902.10870.txt:167`), so the claim has two independent citations |

### 1.2 Sources not read in full

- dypm: only the paper. Docker image gone (DOCK 1).
- Lanctot et al. 2013 Tron SM-MCTS, Bošanský 2016: ARX lists the journal
  as "not read", ADJ read it. Fine, but no one read SMAB (Saffidine 2012)
  beyond the abstract.
- Czech PhD thesis 2026 (TUbiblio), Eisel BSc "Phase Specific Learning in
  Pommerman": not retrieved (ARX 7).
- CodinGame Hypersonic #1/#2 2016 details rest on unrendered blog snippets
  with contradictory depths (ADJ 1.2).
- Albatross (2402.03136): ADJ says "abstract only", LRN has the PDF text in
  scratch (`learning-hybrid/pdfs2/2402.03136.txt`). Minor inconsistency.

### 1.3 Claims not verified

| Claim | Where | Status |
|---|---|---|
| Tournament uses `PommeFFACompetition-v0` from this package, 801-step quirk included | LOC 1, GOR 3.1 | UNVERIFIED. The harness is not in the repo. Note `requirements.txt` still pins `docker`, `Flask`, `requests`, while `DockerAgent` is gone from `FW/agents/__init__.py`. The server may run each agent behind HTTP in its own container (then RSS is per agent) or in-process (then the opponent shares RSS and GIL). Ask. |
| How "timeout = Stop" is enforced | nobody | UNVERIFIED and design-relevant. If the harness runs `act` in a thread and stops waiting after 500 ms, our late computation keeps running and steals the next move's CPU under the GIL. A hard internal deadline with margin is mandatory either way. |
| Python 3.12 on the server | LOC 5.4 calls it unknown | Partly resolved: manual p. 2 (`conda create ... python=3.12`) and `env.yml` (`python=3.12.*`), and manual p. 4 "This setup will be used to run your agent on the challenge server". OS unknown (manual tested Ubuntu 22.04 and Windows). |
| i5 slowdown 2.5-3.5x | LOC 5.4 | See finding 5; GB6 suggests about 3.4x. Still UNVERIFIED for CPython. |
| Torch import RSS 250 MB | LOC 6 | macOS only, includes 80 MB pyglet Cocoa. Linux x86 UNVERIFIED. |
| hakozaki crashes in 1v1 | DOCK 5 | Bytecode reading only. UNVERIFIED by running. |
| Lean simulator 4 us per step | LOC 5.2 | Simplified rules, no kicks. Full rules "+30-60%" is a guess. |
| Hypersonic Table 2 ablation is 1v1 | ADJ 1.1, ARX 5.5 | The table caption says "500 games per pair" without the player count (`arxiv-sweep/txt2/hypersonic_2203.09608.txt:535-538`); only Table 3 is explicitly 1v1. UNVERIFIED that +25.8 points for OP was measured in 1v1. |
| WS2025 JKU results | GH, PLAN | Single self-reported README. |

### 1.4 Contradictions between reports

| # | Side A | Side B | Verdict |
|---|---|---|---|
| C1 | Episodes last 801 steps, `step_count` lags (LOC 1.9) | "800 step cap" (PLAN, GOR 3.1, LRN 0.2, the brief) | **LOC is right for this env.** `_get_done` runs before `self._step_count += 1` (`FW/envs/v0.py:340-354`) and `get_done` tests `step_count >= max_steps` (`FW/forward_model.py:593`). The tournament harness may differ (UNVERIFIED). Design for "about 800", read the actual step from our own counter, not `obs['step_count']`. |
| C2 | Flames "deadly t+1 and t+2, free at t+3" (GOR 3.2) | "lethal at the end of steps L, L+1, L+2" (LOC 1.7, GH) | Same fact, different indexing: GOR omits the explosion step itself, where death is also checked (`FW/forward_model.py:488-493`). Checked against `FW/characters.py:170` (life 2) and the tick code (`FW/forward_model.py:143-158`). Use LOC's formulation. |
| C3 | Gorog write-up existence UNVERIFIED (GOR 0) | Write-up found, OSF 6ty43 (ARX 2) | ARX is right; the PDF is in scratch (`arxiv-sweep/pdfs/osf_gorog2019.pdf`). |
| C4 | Pessimism makes play drawish (ARX 2) | Pessimism 0 to 3 is a big win gain (Osogami); TP-MCTS beats SP-MCTS in Weil Table 2 | See finding 4. ARX overgeneralises. |
| C5 | Sample the root move from a regret-matching mixed strategy (CODEX "Search" 4) | Deterministic tie-break beat random (Görög OSF sec. 2.5); deterministic final moves better (Boney, ARX 5.3); deterministic better on large boards (Lanctot Tron, ADJ 6.2) | Evidence favours deterministic play. ADJ's compromise (mix only when max-min and min-max disagree) is the defensible version. Mixing is UNVERIFIED to help in any Bomberman-like game. |
| C6 | No NN at play time (CODEX "Time and learning") | Conditional distilled CNN (LRN 8), GPU expert iteration (PLAN Next 4) | PLAN's "GPU box" is outdated: dev hardware is the M4 Pro only (brief). LRN's MPS throughput numbers make training cheap, but label generation is CPU-bound. Not a contradiction about facts, only priority; CODEX and LRN agree the net is last. |
| C7 | Hakozaki port: reachability sweeps "as numpy boolean shifts ... about 1 ms per leaf" (DOCK 3.8) | Vectorised numpy is slower than plain Python at 11x11; Python-int bitboards are 5x faster for time-indexed escape (LOC 5.2) | LOC measured; DOCK estimated. Use int bitboards. |
| C8 | Frankfurt port "about 6 s, infeasible" (GOR 4), assumes 100 us per step on the i5 (framework `ForwardModel.step`) | Lean simulator about 4 us on M4, about 12-14 us on i5 (LOC 5.2, UNVERIFIED) | GOR's feasibility table is about 7x too pessimistic if the lean simulator materialises. Enemy-far depth 6 (about 9k steps) becomes about 0.1-0.15 s on the i5. Enemy-near depth 5 is still infeasible. |
| C9 | "Batching helps little on CPU" (LRN 5) | "Batching helps more on x86 than here" (LOC 6) | Both measured only on Apple Accelerate/AMX. Unknown for x86 oneDNN. Irrelevant unless a net ships. |
| C10 | 8x64 conv forward 0.43 ms (PLAN) | 0.54 ms (LOC 6), 64x6 0.47 ms (LRN 5) | Measurement noise, same machine; all non-transferable to x86 (LOC caveat). |
| C11 | "Opponent prediction is the cheapest large gain" (ADJ TL;DR 3, Hypersonic paper) | "Predicting opponents failed while blocking risky moves worked" (Hypersonic forum postmortems, ARX 6) | Not contradictory once split: use prediction for offence and planning, worst case for safety. LRN 4 and ADJ 7 item 4 both say this. Note the Hypersonic engine lets players share cells and has no kicks, so prediction errors are cheaper there than in Pommerman, where body blocking and kicks punish them. |
| C12 | "Decoupled UCT is the best performer" (PLAN) | Decoupled Thompson sampling beat UCB in Pommerman FFA (Boney, ARX 5.3) | Both are 4-player or GGP results. Moot if we do not build MCTS. |
| C13 | Codex: "deadline around 350 ms" | ADJ 6.4 and PLAN: 300 ms search budget | With a 3.5x factor and an unknown harness, 300 ms is the safer default; make it a measured constant. |

### 1.5 Numbers that look wrong or inconsistent

- PLAN: "Top 3 search teams won 87.1% and lost 2.7% against the two best
  RL teams over 22.5k games". The 87.1% is over 6,000 matches (5,227 W,
  162 L, 611 T); 22,500 is the total of all pairings in the study
  (`osogami_1902.10870.txt:489-492`).
- PLAN and ADJ: "3-5k steps in a 300 ms budget on the i5". That is the
  framework `ForwardModel.step`. LOC's lean simulator gives 22-33k on the
  i5 (estimate), and with finding 5 more like 18-25k. Reports mix the two
  numbers; any depth estimate must say which simulator it assumes.
- LRN 6: "A/B match at full 300 ms budget, 250-350 games/h" holds only if
  one side is a cheap zoo agent. Our agent vs our agent at 300 ms and about
  400 steps is about 240 s per game per core, about 180 games/h on 12
  workers. Self-play A/B tests at full budget are therefore 2x slower than
  stated.
- LRN 6: "resolving 3 points at 2 SE needs 1,000-2,000 games" is for one
  proportion. A difference of two win rates from independent samples needs
  about twice that; paired seeds help.
- ARX 2 item 1 quotes "draws reduced 5-10x" as a property of Görög's agent;
  the source says this was reported by other agents and may not improve
  strength (finding 3).
- PLAN "template MCTS vs SimpleAgent 3/3 in 6 games" is too small to mean
  anything; the template's 450 ms wall-clock loop
  (`student_agents/heuristic_agent/heuristic_agent/heuristic_agent.py:29-32`)
  will regularly exceed 500 ms on the i5, which makes template-derived
  opponents emit Stop under pressure. That is an exploitable property of
  the field, not only our risk.

## 2. Weakly supported conclusions

| Conclusion | Support | Weakness |
|---|---|---|
| "Search beats learning" | Osogami 2018 head-to-head; Huynh 2024 PPO vs gorogm | 2v2, partially observable, 100 ms, 2018-era RL. Plausible for us, but not measured in 1v1 FO. |
| Min for self, average for opponent | hakozaki, dypm, Görög `min + 0.1*avg` | All 2v2 PO team play, opponents were 2018 bots. ARX 11 already flags this. |
| Anti-draw rules cut draws 5-10x | Görög OSF, hearsay | 2v2, radio, ring patrol invalid on our boards (finding 3). |
| Beam search beats MCTS 96.6% | Hypersonic, C++, 1.45M actions per 500 ms | Different rules (no kick, shared cells, 8-tick fuse), 2-3 orders of magnitude more nodes. Its MCTS was single-player with predicted opponents, so it does not test SM search at all. |
| Opponent prediction +25.8 points | Hypersonic Table 2 | Player count not stated in the caption (1.3); Hypersonic has no body blocking. |
| SimpleAgent is a useful benchmark | All reports | SimpleAgent suicides 25 of 60 games against a statue (LOC 3). Beating it says little. The real field is template MCTS, very_simple_agent, DQN, BFS heuristics (GH). |
| JKU mid-field is template MCTS | One README | n = 1, self-reported, previous year. |
| Exact safety filter is "the single most repeated ingredient" | Many sources | Well supported, but "exact" is only exact given an opponent model; under body blocking and kicks the worst case over opponent moves can make every action unsafe. Fallback behaviour is unspecified in every report except GH hole 13. |
| Python can afford depth-2 joint max-min | LOC 5.3 estimate | No full-rules simulator exists yet; the 10 us node is a guess. |
| Torch fits in 500 MB | macOS RSS 250-315 MB | If the opponent's process is the same (in-process harness), two torch agents plus pommerman can exceed 500 MB (UNVERIFIED). |
| Draw contempt values (delta in {0.25, 0.5, 1}) | LRN 3, chess contempt | No Pommerman evidence; with 1-2 games per pairing a loss is far worse than a draw for advancement. |

## 3. My own investigation of the five most design-relevant gaps

### 3.1 Tournament format (manual, slides, prior JKU table)

- Manual p. 7-8: round tournament or groups; best of each group advance.
  Point only for a win with the opponent destroyed; secondary criterion
  "the total number of items collected by the agents during the games".
- Slides p. 7: points per round 3 / 5 / 12; graded on understanding,
  description.txt, correct structure, running "without syntax, runtime or
  timeout errors"; Round 1 goal "collecting more than 10 power-ups".
  Placement is not listed as a grading criterion. Since performance is the
  stated objective that does not change the design, but it lowers the
  value of risky late-game aggression in early rounds.
- Shlok WS2025 table (self-reported): group sizes 3 to 6, one game per
  pairing in group stages, two in the final stage; R1 stage 0: 4 games,
  12 items. If R1's ">10 power-ups" is per round total, that is 3 items per
  game, trivially reachable; if per game, it is hard (only 20 items exist,
  P(item | wood) = 20/36, LOC 1.2).
- Round 1 deadline is 07.12.26 (slides p. 6), two days from today.

Design consequence: optimise for "never lose" first, "win" second, items
third; test with small-sample tournament simulations (bootstrapped
group stages), not only 1000-game means.

### 3.2 Board structure (framework code + 2000 generated boards)

- Second-row ring blocked by rigid walls on 98.9% of boards (finding 3).
- LOC already measured: agents connected through passage alone on 3/3000
  boards, so wood clearing is mandatory before any fight. Combined with the
  ring finding, Görög's "going around" and Hypersonic's "distance to centre"
  terms need a replacement: a BFS-through-wood distance to the opponent
  (wood cells cost a bomb cycle, about 12 steps) is the natural progress
  measure for anti-draw.

### 3.3 Weil et al. tables (full text in scratch)

Verified as in finding 4. Additional detail: the official-env run used
random start positions and SimplePy; the "overly defensive" explanation is
the authors' hypothesis ("A potential reason ... could be",
`kye_2305.13206.txt:882-887`), not a measured cause.

### 3.4 i5-6400 speed

GB6 ratio about 3.4x (finding 5). PassMark 2.3x. LOC's 2.5-3.5x range is
reasonable but its planning value of 3x is optimistic. Cheapest real
measurement: any Skylake-era x86 machine or a cloud VM pinned to Skylake
(e.g. a Skylake-SP instance), running the same benchmark scripts with
Python 3.12. Until then gate depth by measured per-node time at run time,
never by a fixed depth.

### 3.5 Harness, timeout and memory semantics (framework code)

- `check_submission.py:45-48` passes `env.reset()` element 0, which is the
  tuple of both observations (LOC noted this); our `act` must accept both
  shapes.
- `requirements.txt` keeps `docker`, `Flask`, `requests`, `websockets`, but
  the framework has no Docker or HTTP agent classes
  (`FW/helpers/__init__.py:29-37` references `agents.DockerAgent`, which
  `FW/agents/__init__.py` does not export). Either the server uses its own
  wrapper (likely a process per agent, which would make "exceeding memory
  loses the game" enforceable per agent) or these are leftovers. Unknown.
- Hard consequence regardless: an anytime search with an internal deadline
  checked every N nodes, `gc.disable()` during `act` (ADJ 6.4), and no
  work after returning.

## 4. Open questions, ranked by impact on the design

### (a) Only the tutors can answer

1. How is the 500 ms enforced: separate process per agent, thread with
   timeout, or wall clock around a blocking call? Does an overrunning `act`
   keep running? Is constructor time limited (precomputation in
   `__init__`)?
2. How many games per pairing in each stage, are seats swapped, and is the
   group ranking wins, then total items? Is the item total per round or
   per stage?
3. Is memory measured per agent process, and does the opponent share our
   process?
4. Is multiprocessing or threading allowed at play time (4 cores)?
5. Is the server env exactly `PommeFFACompetition-v0` from this package
   (801 steps, full observability), on Python 3.12, Linux?
6. Round 1 goal: more than 10 items per game or in total?
7. Does module-level state persist across games (same process)?

### (b) Only experiments can answer

1. Per-node cost of a full-rules lean simulator plus bitboard escape check
   on an x86 Skylake-class CPU (sets the whole search budget).
2. Head-to-head of the three candidate decision layers below at equal
   time (section 5).
3. Pessimism level and own-survivability clipping (dypm footnote 3) vs
   win, loss and tie rates against a realistic zoo (template MCTS run at an
   i5-equivalent budget, very_simple_agent, SimpleAgent, a DQN, our own
   variants).
4. Does a frozen-agent leaf (Görög) at depth 2-4 avoid suicides, or is a
   time-indexed escape check at every leaf needed (GOR 6)?
5. Deterministic vs mixed root policy in standoffs.
6. Torch import RSS and conv latency on Linux x86 (only if a net is
   considered).
7. Tournament-format simulation: probability of advancing from a 5-agent
   single-game round robin for each candidate, not just mean win rate.

### (c) More research could answer

1. Past JKU brackets and winners (Wayback Machine once it is back;
   course chat history).
2. NeurIPS 2019 finalists 2 and 3 and their tie rates.
3. dypm implementation details beyond the paper (none public so far).
4. Whether any 1v1 fully observable Pommerman agent (11x11) has published
   results (none found by ARX or GH).

## 5. Assessment: three strongest candidates and the discriminating experiment

All three share the same foundation, which should be built first because
every candidate needs it: a full-rules lean simulator verified by
differential tests against `FW/forward_model.py`, an exact opponent stat
tracker, a time-indexed bitboard escape check, and a hard anytime deadline.

1. **A: Osogami-style one-ply matrix plus pessimistic scenario leaf.**
   Enumerate all at most 36 joint actions once; for each successor run the
   agent-free bomb rollout (shared across successors with identical bombs)
   and score time-indexed safe-cell counts discounted by opponent arrival
   time (DOCK 3.4). Own value = min over opponent actions, opponent value =
   average; then a weighted objective for items, wood, trap pressure and a
   wood-aware distance-to-opponent anti-draw term instead of hakozaki's
   items-first cascade. Cheapest, most explainable, proven winner in 2018,
   leaves most of the budget unused (so it is also the safest under an
   unknown i5 factor).
2. **B: Görög-style shallow max-min.** Joint-action max-min to depth 2
   when the opponent is within interaction range (own-only plies beyond,
   to depth 4-6), `min + 0.1*avg` backup, Görög's evaluation terms
   corrected for 1v1, escape-aware leaf, iterative deepening with move
   ordering. Strongest documented agent family; deeper own planning for
   traps and kicks; budget-sensitive.
3. **C: Hypersonic-style survivable beam with opponent prediction.**
   Root pruned by exact survivability and a two-turn `can_kill` check,
   opponent predicted by running our planner for it, then a narrow beam
   (width 30-60, local beams per cell) over our own moves to horizon 10-12.
   Best at long-horizon item and wood planning (the tiebreak), weakest at
   close-quarters simultaneity.

**Single most discriminating experiment.** On the shared foundation, run
all three as interchangeable decision layers with the same evaluation
function at an i5-equivalent wall-clock budget (M4 budget divided by the
measured or assumed 3.5x factor), in a round robin among themselves and
against the zoo, both seats, paired seeds, and report per pairing W/L/D,
self-kills, timeouts, and items, plus a bootstrapped "probability of
winning a 5-agent single-game group" from those results. The
close-quarters subset (games where agents come within blast range) is
where A and B differ; the item and draw counts are where C differs. If A
is within noise of B at a tenth of the compute, ship A and spend the
budget on robustness; if B wins close quarters decisively, B; if C
dominates items without extra losses, graft its beam onto A or B for the
far-from-opponent phase.

## 6. Sources

Local: `AI_challenge_Manual.pdf` (pp. 4-8), `AI_challenge_introduction_slides.pdf`
(pp. 3-7), `pommerman_students/env.yml`, `requirements.txt`,
`FW/utility.py:39-155`, `FW/envs/v0.py:325-355`, `FW/forward_model.py:590-598`,
`FW/characters.py:140-170`,
`student_agents/heuristic_agent/heuristic_agent/{heuristic_agent.py,mcts.py}`,
`student_agents/check_submission.py`. Scratch (read only):
`arxiv-sweep/txt2/{osf_gorog2019,kye_2305.13206,osogami_1902.10870,hypersonic_2203.09608}.txt`,
`github-sweep/Shlok/README.md`.

Web: [Geekbench i5-6400](https://browser.geekbench.com/processors/intel-core-i5-6400),
[CPU Monkey i5-6400 GB6](https://www.cpu-monkey.com/en/benchmark-intel_core_i5_6400-geekbench_6_single_core),
[Geekbench M4 Pro result](https://browser.geekbench.com/v6/cpu/15358503),
Wayback CDX API for rainbows.cp.jku.at (offline at time of query).

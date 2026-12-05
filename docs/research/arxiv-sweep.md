# Pommerman / Bomberman literature sweep

Date: 2026-12-05. Scope: systematic academic sweep complementing
`docs/plans/agent-research.md`. Everything already summarised in that plan doc
is only repeated where this sweep adds detail or a correction.

Raw material (API dumps, PDFs, extracted text) lives outside the repo under
`/private/tmp/claude-501/s/701272290349/scratchpad/research/arxiv-sweep/`
(`arxiv/`, `s2/`, `openalex/`, `pdfs/`, `theses/`, `txt2/`, `txt3/`). That
directory is scratch and may be wiped.

## 1. Method and coverage

| Source | Query | Hits |
|---|---|---|
| arXiv API | `all:pommerman`, paginated (start 0/100/200) | 26 (totalResults = 26) |
| arXiv API | `all:bomberman` | 3 (2 of them are Pommerman papers, 1 is Hypersonic 2203.09608) |
| Semantic Scholar citations | 1809.07124 (94), 1807.06919 (64), 1905.01360 (19), 1902.10870 (15), 1907.11788 (10), 2305.13206 (4) | 157 unique citing papers, 33 mention Pommerman/Bomberman in title or abstract |
| Semantic Scholar bulk search | `pommerman` / `bomberman` | 40 / 45 |
| OpenAlex | `search=pommerman` and `fulltext.search:pommerman` | 141 (full-text hits, mostly tangential citations) |
| OpenAlex | `title_and_abstract.search:bomberman` | 50 |
| Web search | theses (TU Darmstadt, Maastricht, Utrecht, Delft, Leiden, Groningen, ZHAW, DiVA, Malta), CoG/CIG/AIIDE/FDG/ToG, CodinGame Hypersonic | see sections 6 and 7 |

Notes on coverage:

- arXiv's API searches metadata only, so papers that use Pommerman without
  naming it in the abstract were found through citation crawl and OpenAlex
  full-text search instead.
- Semantic Scholar's citation lists are incomplete (94 citations of the
  Pommerman paper vs 112 in OpenAlex). The union of S2 + OpenAlex + web is
  the best available; Google Scholar itself was not queried directly
  (no API, scraping blocked). UNVERIFIED: whether Google Scholar holds
  additional Pommerman-using papers not in S2/OpenAlex.
- Most of the 141 OpenAlex full-text hits only cite Pommerman in a
  related-work list (MARL surveys, benchmark papers such as SMAC, Neural MMO,
  VMAS, Habitat). Those are excluded from the tables below; the filtered list
  is in section 4.

## 2. Headline findings not in the plan doc

1. **Görög's own write-up of the 2019 winner exists**: "The Pommerman 2019
   Winner Algorithm", OSF preprint, 2024-11-10,
   https://doi.org/10.31219/osf.io/6ty43 (PDF https://osf.io/6ty43/download).
   Confirms Görög's agent was 2nd at NeurIPS 2018 (that is the "eisenach"
   team) and 1st in 2019 "by a wide margin". New, decision-relevant details
   (section 5.1): an explicit anti-draw design that cut draws "by a factor of
   5-10x", a deterministic tie-break that beat random tie-breaking, a
   transposition cache that was disabled because it made play "remarkably
   worse", and kick-ability inference from observations. It also notes
   "another strong finalist in 2019 had 43.6% of his matches end up tie".
2. **Pure pessimism produces draws against weak opponents.** Weil et al.
   (2305.13206, Table 3): against the real Python SimpleAgent, single-player
   MCTS that plugs in a SimpleAgent-like opponent model won 0.78 with 0.12
   ties, while two-player (alternating, worst-case-ish) MCTS won only 0.66 with
   0.32 ties. Osogami (1902.10870, sec. 4.2): raising pessimism from 3 to 4
   lowered losses 5.1% to 4.2% but raised ties 17.1% to 22.7%. With draw = 0
   for us, the pessimism level must be tuned for wins, not for not-losing.
3. **Osogami's evaluation is asymmetric, not plain min**: own survivability is
   the minimum over opponents' actions, but opponent survivability is the
   **average** over joint actions; they report average worked better than
   min or max (1902.10870, sec. 3.3). dypm also clips its own survivability
   at a threshold "to be more aggressive" (footnote 3). Same pattern as
   Görög's `min + 0.1*avg`: worst case for safety, average for attack.
4. **Fixed-depth tree search + decoupled Thompson sampling** (Boney et al.,
   2012.12186, IEEE ToG 2021): 100 iterations/step, depth 20, no reward
   shaping, 51.3% wins vs 3 SimpleAgents in FFA (FDTS+UCB 40.8%,
   MCTS+UCB 42.3%, flat MCS+TS 37.3%). Adding every visited node to the tree
   (FDTS) beat standard MCTS expansion, and Thompson sampling beat UCB1 here.
   This is a data point against "decoupled UCT is the best" as a default
   (plan doc cites Tak, Lanctot, Winands 2014).
5. **Hypersonic paper details that transfer directly** (2203.09608): an
   explicit evaluation function with weights, an 8-turn BFS survivability test,
   a 2-turn exhaustive `can_kill` test, first-move pruning, local beams per
   position, Zobrist dedup, and opponent prediction by running the same search
   for each opponent while assuming everyone else stands still. Ablation:
   vanilla beam 19.0% vs full 59.4% win (section 5.5).
6. **CodinGame Hypersonic postmortems** (forum, not peer reviewed): several
   top-25 players report that predicting opponents failed while blocking
   risky moves worked, and the #6 player "was actually losing a lot more to
   poor score than death". Relevant because our tiebreak is power-ups.
7. **The closest published setting to ours is "OneVsOne-v0"**: 8x8,
   2 agents, fully observable. It exists in our framework
   (`pommerman_students/pommerman/constants.py:12-15`,
   `pommerman_students/pommerman/configs.py:20-36`, no
   `is_partially_observable` flag). The Borealis papers (1812.00045,
   1904.05759, 1907.11703, 1907.10827, 1907.09597) and the ISCAS 2021 APF
   paper used this 2-player mini board, all for RL. Pure MCTS with 75
   rollouts there got mean episodic reward -0.23 vs SimpleAgent with ties
   counted as -1 (1907.11703, sec. 5). Nothing published uses 1v1 on 11x11.
8. **2018 preliminary FFA competition (June 2018)**: won by Yichen Gong's
   team with the FSM + depth-limited tree search agent from Zhou et al.
   (FDG 2018), 22 wins of 35; Görög was 2nd with an edited SimpleAgent, 8 of
   35 (1809.07124, "FFA competition" section). So the "hybrid search agent"
   in the plan doc was itself a competition winner.

## 3. Corrections / refinements to the plan doc

| Plan doc says | Sweep finds | Source |
|---|---|---|
| "No published work in our exact setting (1v1, 11x11, fully observable)" | Correct for 11x11. But 1v1 fully observable 8x8 ("OneVsOne-v0" / "Mini-Pommerman") was used by six papers, all RL-centric. Hypersonic is 1v1-capable and fully observable but different rules (8-tick bombs, 200 turns, box score tiebreak). | sec. 2 item 7 |
| "Simultaneous-move MCTS: decoupled UCT is the best performer empirically" | In Pommerman FFA, decoupled Thompson sampling with fixed-depth tree search beat decoupled UCB in every planner tested. Tak et al. 2014 did not test Pommerman. Treat selection rule as something to A/B test. | 2012.12186 Table II |
| Osogami "Score = own survivability / opponent survivability" | Own survivability is worst case (min), opponent survivability is averaged, own survivability clipped for aggression. Pessimism level 3 was optimal; 4 traded losses for ties. | 1902.10870 sec. 3.3, 4.2 |
| Görög frankfurt: score = min + 0.1*avg, opponents branched when near | Consistent with his write-up: per-agent depth by visibility/distance/team, ego 3-6 plies, zero-sum minimax, events time-stamped so earlier pickups / later deaths score better, bombs ticked forward after the search horizon. Adds anti-deadlock rules (see 5.1). | osf.io/6ty43 sec. 1.7, 2.2, 2.4 |
| "the literature's Python forward model is too slow (1 ms/step)" | The 1 ms figure is Zhou et al. on an i7-6700HQ, 2 ms per state copy (FDG 2018 sec. 3.2). Perez-Liebana et al. measured the official Python env at 5.3k ticks/s and their Java port at 241.4k ticks/s on an i7 (AIIDE 2019 sec. 2). Our 24 us lean step (~41k/s) sits between. | par.nsf.gov/servlets/purl/10132605; AIIDE-19 paper |
| dypm "single-threaded Python at 100 ms" | Confirmed, plus: hakozaki was Java, eisenach C++, both multithreaded; dypm lost a competition match likely due to timeouts because it "does not implement any mechanisms for measuring the elapsed time". | 1902.10870 sec. 4.1 |

## 4. Full table: papers that actually use Pommerman

Legend: Set. = game setting used. FO = fully observable, PO = partially
observable. "In plan" = already summarised in the plan doc.

| # | Paper (year, venue) | Set. | Method | Key quantitative result | Code |
|---|---|---|---|---|---|
| 1 | Resnick et al., Pommerman: A Multi-Agent Playground (2018, AIIDE-WS MARLO), arXiv 1809.07124 | env paper | env + 2018 FFA prelim competition | Gong (FSM+tree search) 22/35 wins, Görög 8/35; SimpleAgent ~20% FFA win rate vs 3 SimpleAgents | github.com/MultiAgentLearning/playground |
| 2 | Resnick et al., Backplay (2018), 1807.06919 | FFA PO | curriculum from one demonstration (reverse start states) | sample efficiency gains vs reward shaping / BC; RL only | not checked |
| 3 | Zhou, Gong et al., A Hybrid Search Agent in Pommerman (2018, FDG) | FFA (FO per AIIDE-19 summary) | FSM (evade/attack/explore) + depth-limited search in attack/evade; BFS, MCTS, flat MC | Exploit-only flat MC best; MCTS worst search variant (Exploit beats MCTS 76.3% head-to-head); all beat SimpleAgent ~88-96% pairwise. In plan. | none found; tech statement normand-1024.github.io/files/Pommerman-TechnicalStatement.pdf |
| 4 | Osogami & Takahashi, Real-time tree search with pessimistic scenarios (2019, ACML), 1902.10870 | Team PO | depth-1 tree + deterministic pessimistic scenario | top-3 search teams 87.1% W / 2.7% L vs RL teams; pessimism 0 to 3: 36.9% to 77.8% vs pessimism-0 dypm. In plan, details sec. 3 | Docker images multiagentlearning/{hakozakijunctions,dypm.1,dypm.2} |
| 5 | Resnick, Gao, Görög, Osogami, Pang, Takahashi, Pommerman & NeurIPS 2018 (2020, Springer CiML book ch.) | Team PO | competition report | NOT ACCESSIBLE (closed access, OpenAlex oa_status closed); cited by 2305.13206 as source for "eisenach: minimax, average depth 2" | n/a |
| 6 | Görög, The Pommerman 2019 Winner Algorithm (2024, OSF preprint) | Team Radio PO | exhaustive joint-move depth-limited minimax, C++ (fork of pomcpp), OpenMP | 2nd NeurIPS 2018, 1st NeurIPS 2019; anti-deadlock cut draws 5-10x (self-reported) | github.com/gorogm/pommerman_cpp, gorogm/pommerman_python |
| 7 | Peng, Pang, Yuan, Gao, Continual Match Based Training (2018), 1812.07297 | Team PO | A2C population, COMBAT, pathfinding macro-actions | "navocado", best learning agent NeurIPS 2018 | not checked |
| 8 | Gao et al., Skynet (2019), 1905.01360 | Team PO | PPO + shaping + action pruning + curriculum | 2nd best learning agent 2018. In plan (via action pruning) | BorealisAI/pommerman-baseline |
| 9 | Gao et al., On Hard Exploration (2019, AIIDE), 1907.11788 | FFA/Team | PPO, action filter (MinEvadeStep) | In plan | BorealisAI/pommerman-baseline |
| 10 | Kartal et al., Using MCTS as a Demonstrator within Async Deep RL (2018), 1812.00045 | 1v1 8x8 FO | A3C + terminal prediction + MCTS demonstrator | learns faster vs Static and SimpleAgent | not checked |
| 11 | Kartal et al., Safer Deep RL with Shallow MCTS (2019), 1904.05759 | 1v1 8x8 FO | PI-A3C, MCTS (75/150 rollouts) demonstrator | random exploration suicide probability ~0.40 per agent; corridor example: 1 safe path of 59 | not checked |
| 12 | Kartal et al., Action Guidance with MCTS (2019, AIIDE), 1907.11703 | 1v1 8x8 FO | same line | pure MCTS 75 rollouts: mean reward -0.23 vs SimpleAgent (ties = -1); pure A3C -0.27 | not checked |
| 13 | Kartal et al., Terminal Prediction as Auxiliary Task (2019, AIIDE), 1907.10827 | 1v1 8x8 FO | A3C-TP | better learning efficiency | not checked |
| 14 | Hernandez-Leal et al., Agent Modeling as Auxiliary Task (2019, AIIDE), 1907.09597 | 1v1 8x8 FO | A3C + opponent policy prediction head | stabilises learning vs A3C | not checked |
| 15 | Perez-Liebana, Gaina et al., Analysis of SFP Methods in Pommerman (2019, AIIDE), doi 10.1609/aiide.v15i1.5226 | FFA/Team, VR 1/2/4/inf | MCTS vs RHEA vs OSLA vs rule-based, 200 iters, depth 12, random opponent model, linear heuristic | FFA FO vs 3 rule-based: MCTS 46.5% W / 42.0% T / 11.5% L; RHEA 33.0/22.0/45.0. MCTS vs 3 OSLA 91.5% | github.com/GAIGResearch/java-pommerman |
| 16 | Malysheva et al., Relevance Graphs / MAGNet (2018/2019), 1811.12557, 2012.09762 | Team | graph attention MARL | claims to beat DQN, MADDPG, MCTS baselines | not checked |
| 17 | Meisheri et al., Accelerating Training with IL+RL (2019), 1911.04947 | Team | BC on noisy expert, then PPO | beats baselines within 100k games | not checked |
| 18 | Meisheri, Khadilkar, School of hard knocks (2021, CODS-COMAD), 2102.11762 | Team | PPO curricula, fixed 100k games | training against all opponents from the start beat staged curricula | not checked |
| 19 | Khadilkar et al., Sample Efficient Training ... Limited Teammate Communication (2020), 2011.00424 | Team Radio | IL seed, explicit radio protocol, shaping, action masking | competitive within 0.5M games | not checked |
| 20 | Shah, Singh, Talegaonkar, Multi-Agent Strategies for Pommerman (2018, tech report) | ? | survey of RL strategies | UNVERIFIED (no PDF found) | ? |
| 21 | Panwar et al., A Fast Evolutionary adaptation for MCTS (FEMCTS) (2021), 2111.13770 | FFA/Team, Java env | MCTS + evolutionary rollouts | FFA vs mixed: MCTS 32-34% still beats FEMCTS 18-26%; team: FEMCTS beats RHEA 66%, loses to MCTS 28% | github.com/Neilchat/pommerman |
| 22 | Yang et al., Efficient Searching With MCTS and Imitation Learning (2021, IEEE Access 9:48851), doi 10.1109/ACCESS.2021.3061313 | FFA | hierarchical MCTS (main tree + evade/attack/balance sub-tree, KL-gated mix) + action filters + CNN prior from Backplay | ~70% win vs 3 SimpleAgents after training; vanilla MCTS 200 rollouts too slow for 100 ms | not found |
| 23 | Combined RL via Artificial Potential Field (2021, ISCAS), doi 10.1109/ISCAS51556.2021.9401286 | 1v1 | APF features + APF reward shaping for A2C/ACKTR | faster learning than A2C/ACKTR (abstract only, paywalled) | ? |
| 24 | Performance Analysis ... DQN ... Compound Training (2021, MLBDBI), doi 10.1109/MLBDBI54094.2021.00132 | ? | IL for survival, then DQN | "+4% wins" (abstract only) | ? |
| 25 | Research on MCTS Method of Adaptive Resource Scheduling for Multi-agent Game (2021, ICFEICT), doi 10.1145/3474198.3478175 | ? | switches search algorithm by danger level | abstract only, no numbers | ? |
| 26 | Boney et al., Learning to Play Imperfect-Information Games by Imitating an Oracle Planner (2021, IEEE ToG), 2012.12186 | FFA FO oracle, PO follower | FDTS + decoupled Thompson sampling, distilled to CNN | 51.3% W vs 3 SimpleAgents, no shaping (details 5.3) | github.com/rinuboney/l2p-pommerman |
| 27 | Weil, Czech, Meuser, Kersting, Know your Enemy (2023, ALA@AAMAS), 2305.13206 | FFA PO | AlphaZero-style MCTS with deterministic opponent models; SP-MCTS and TP-MCTS | see 5.2. In plan (partly) | github.com/jw3il/PommerLearn, github.com/jw3il/pomcpp2 |
| 28 | Huynh et al., Multi-Agent Training for Pommerman: curriculum + population self-play (2024, CTU JISD), 2407.00662 | Team | PPO, curriculum, PBT self-play | In plan | not checked |
| 29 | Helfenstein et al., Checkmating One, by Using Many (M2CTS) (2024/2026, IEEE ToG), 2401.16852 | chess, "generalisation to Pommerman" | phase-specific expert nets + MCTS | Pommerman only as a secondary test (abstract) | not checked |
| 30 | Sun et al., Decision-making with Speculative Opponent Models (DOMAC) (2022/2024, IEEE TNNLS), 2211.11940 | Pommerman as 1 of 8 benchmarks | actor-critic with speculative opponent model + distributional critic | RL, not relevant to search | not checked |
| 31 | TLeague (Tencent) (2020), 2011.12895 | Team PO | CSP-MARL, PPO + LSTM, 35% self-play + 65% PFSP | beats SimpleAgent and navocado (curve only) | github.com/tencent-ailab/tleague_projpage |
| 32 | Arena toolkit (2019), 1907.09467 | wrapper | MARL toolkit | n/a | not checked |
| 33 | Pow-Wow dataset (2020, ICML-WS), 2009.05940 | Team Radio | human communication dataset | n/a | not checked |
| 34 | Automated Gaming Pommerman: FFA (2019), 1907.06096 | FFA | student-level DQN-style report | no usable numbers | n/a |
| 35 | Iterative Update and Unified Representation for MARL (2019), 1908.06758 | Pommerman among envs (OpenAlex full text) | GAN-inspired MARL | not relevant | n/a |
| 36 | Bombalytics (2020, Computer Graphics Forum), doi 10.1111/cgf.13965; Visualizing the Evolution of Multi-agent Game-playing Behaviors (2022, EuroVis posters), doi 10.2312/evp.20221111 | competition replays | visual analytics of agent strategies | not checked in full | n/a |
| 37 | Towers of Saliency (2019, ISS), doi 10.1145/3343055.3360747 | Pommerman | saliency visualisation of DRL | n/a | n/a |
| 38 | CATArena (2025/2026, ICML), 2510.26852 | Pommerman as "hard game" | LLM code agents write game agents | "almost all agent-generated strategies proved ineffective": wandering, self-destruction, inactivity (Appendix M) | not checked |

Also found via OpenAlex full text but only cite Pommerman: Neural MMO,
SMACv2, VMAS, MARLlib, Habitat 3.0, Flatland, Battlesnake Challenge, Obstacle
Tower, MEAL, FightLadder, HIVEX, surveys (1810.05587, 1912.10944, MCTS
review 2103.04931), 2412.07177 (thesis), 2607.17560 (thesis).

## 5. Deep reads (full text)

### 5.1 Görög 2024, "The Pommerman 2019 Winner Algorithm" (osf.io/6ty43)

- Engine: fork of Adrian Alic's C++ pomcpp (github.com/m2q/pomcpp). "Maybe
  the biggest improvement from my 2018 agent to the 2019 one come from fixing
  some bugs in the underlying C++ simulator, making it more similar to the
  official, python game engine." Unit tests for corner cases. Takeaway for
  us: simulator fidelity mattered more than search tweaks (matches our plan
  step 1, differential tests).
- Search: DFS with adaptive per-agent depth limits. Invisible/dead agents
  not simulated; closer agents more plies; ego agent 3-6 plies; "all
  available moves are simulated for each agents, and each combination is
  further expanded". Not MCTS. After the agent horizon, bombs are ticked to
  see casualties. Timer checked during search; depth cut near 100 ms.
- Decision rule: "zero-sum minimax manner: ego-agent and teammate chooses
  move with highest score, while enemies choose the lowest one".
- Scoring: alive teammates minus alive enemies, power-ups, wood destroyed,
  same terms with opposite sign for enemies; events time-stamped:
  "exponentially better to pick up a power-up earlier, but worse to die in
  an explosion earlier".
- Anti-deadlock (sec. 2.4): small negative score if the situation equals the
  one 6 and 12 turns before; when nothing is visible, patrol the ring in the
  second row from the edge (never blocked by rigid walls); teammates circle in
  opposite directions; direction rarely changes. Self-reported effect:
  draws reduced "with a factor of 5-10x according to other strong agents".
  Another 2019 finalist had 43.6% ties.
- Tie-break (sec. 2.5): equal scores pick lowest action id (STOP first).
  Random tie-break "provides worse results".
- Transposition cache (sec. 2.6): cut simulations by almost 10x but "the
  agent performs remarkably worse for some reason", disabled. Hypothesis
  (ours, UNVERIFIED): the hash ignored event timestamps or move-order
  dependent kicks/collisions.
- Kick-ability inference (sec. 2.1): enemy stepped on a kick pick-up seen
  last turn, or enemy moved into a bomb's previous cell and the bomb moved
  the same direction.
- Parallelism: OpenMP, one thread per first-ply ego action, max 6 threads,
  ~2x speedup.

### 5.2 Weil, Czech, Meuser, Kersting 2023 (2305.13206)

- SP-MCTS: only own actions in the tree, opponents' actions from
  deterministic opponent models (SimpleCpp = SimpleUnbiasedAgent from
  pomcpp2, or the learned "RawNet"). TP-MCTS: alternately expands own move
  then the closest opponent's move with negated value (BRS-like), others by
  model.
- AlphaZero setup: CrazyAra framework, RISEv2 mobile net, 11x11x23 input,
  value target win 1 / draw 0 / loss -1, alpha = 0.1 value loss weight, data
  augmentation by rotation/mirroring, 1M SimpleCpp samples for SL.
- Results vs SimpleCpp, 1000 sims (Table 2): SP-MCTS SL 0.78 W, TP-MCTS SL
  0.91 W; SRL (SL then RL) SP-MCTS 0.94. Search depth 12-28, search time
  35-37 ms with SimpleCpp opponent model, 160-316 ms with RawNet opponent
  model (batch size 1).
- Results vs Python SimpleAgent, official env (Table 3): SP-MCTS SL 0.78 W /
  0.12 T; TP-MCTS SL 0.66 / 0.32; RL models 0.65-0.74 W with 0.22-0.32 T.
  Authors: "The search might assume that opponents play too well, resulting
  in an overly defensive play style."
- RL drives passivity: idle share rises over iterations (Fig. 4); RL agents
  stay near start (Fig. 5); target policy had to be sharpened
  (pi' = 0.5 pi + 0.5 onehot(argmax)) to avoid getting stuck after ~15
  iterations.
- Pitfall: "the C++ SimpleAgent behaves differently depending on its agent id
  and start position, resulting in varying average win rates." Relevant if we
  use a ported SimpleAgent as opponent model or benchmark: test both seats.

### 5.3 Boney et al. 2021 (2012.12186), FDTS + decoupled Thompson sampling

- Each player has an independent bandit per node (decoupled), opponents
  subsumed into the environment. Thompson sampling with Beta(S+1, F+1) per
  action on binary outcome.
- FDTS: like MCTS but every node visited along the depth-20 rollout is added
  to the tree, which increases reuse of statistics deep in the tree (Fig. 4).
- 100 iterations per step, depth 20, value = Pommerman reward (no shaping),
  400 games vs 3 SimpleAgents FFA (Table II, W/D/L %): SimpleAgent baseline
  19.2/23.4/57.4; MCS+UCB 35.8/41.0/23.2; MCS+TS 37.3/32.4/30.3;
  MCTS+UCB 42.3/32.5/25.2; MCTS+TS 36.3/37.5/26.2; FDTS+UCB 40.8/36.1/23.1;
  FDTS+TS 51.3/29.0/18.2.
- "deterministic policies perform better in practice": final move = highest
  value, not sampled.
- Implementation: Cython port of the env based on tambetm/pommerman-baselines;
  action mask removes moves into walls or flames.

### 5.4 Osogami & Takahashi 2019 (1902.10870), details beyond the plan doc

- Tree depth L = 1 in both agents; scenario length >= 10.
- hakozaki vs dypm difference: hakozaki records for each cell the time it can
  first be occupied by another agent; dypm records whether a cell has been
  occupied by step t, and limits opponents' "spreading" to a pessimism level
  number of steps.
- Survivability = number of time-position pairs from which the agent survives
  until the scenario end (dypm), computed by forward reachability then
  backward pruning.
- Aggregation: own = min over others' actions; opponent = average; dypm clips
  own survivability at a threshold to be more aggressive.
- Outside interaction, heuristic objectives (break wood, collect items,
  explore unseen cells) with ordinary search.
- Pessimism vs SimpleAgent team: 92.6% to 99.7% wins (level 0 to 3).
  Level 3 to 4 vs dypm-0: losses 5.1% to 4.2%, ties 17.1% to 22.7%.

### 5.5 Kowalczyk et al. 2022, Developing a Successful Bomberman Agent (2203.09608)

- Hypersonic: 2-4 players, FO, bombs explode after 8 turns, 200 turn limit,
  ranking by elimination order then boxes destroyed, 100 ms per turn.
- Bitwise engine: ~1.3-1.45M simulated actions in 500 ms vs 80-90k naive
  (Table 1), i.e. 16x.
- Evaluation (sec. 5): +1 per destroyed box; 0.9*min(5,range) + 0.4*range;
  3.4*min(2,extra_bombs) + 1.7*min(4,extra_bombs) + 0.7*extra_bombs;
  discounted future box destruction (gamma 0.95); +0.05*distance to players;
  -0.04*distance to centre if >20 boxes else -0.1*avg distance to boxes;
  -1000 if dead. Note the concave power-up value (diminishing returns).
- is_survivable: 8-turn BFS assuming no new enemy bombs.
  can_kill: exhaustive 2-round search whether an enemy can trap us.
- Opponent prediction: run the same search for each opponent with others
  static (beam: 15 ms total), then search for us with opponents following
  those sequences.
- Beam: width 500, local beam 12 per position, Zobrist dedup, first-move
  pruning (unsurvivable first moves removed; if a killing move exists, prune
  all others). Ablation vs vanilla (Table 2): ZH 19.0% W; +OP 44.8; +LB 45.2;
  +FMP 45.0; +OP+LB+FMP 57.6; +SC 59.4.
- MCTS variant: SP-MCTS, node stores mean and max, play move with highest
  max; death penalty cannot be large under random rollouts or MCTS stops
  bombing. Simultaneous-move MCTS abandoned (10^4 children per node).
- 1v1 (Table 3, 500 games): Beam beats MCTS 96.6%, RHEA 99%; MCTS beats RHEA
  67.8%.

### 5.6 Perez-Liebana et al. 2019 (AIIDE), SFP in Pommerman

- Java port, 241.4k ticks/s vs Python 5.3k ticks/s.
- Heuristic: weighted deltas vs root (enemies alive 0.17 FFA, woods 0.1,
  blast 0.15, kick 0.15). MCTS K = sqrt(2), depth 12, 200 iterations, random
  opponent model.
- MCTS has the lowest suicide rate and fewest bombs; RHEA bombs ~30 more per
  game and suicides more. MCTS's non-wins vs rule-based are mostly ties (42%).
  Same draw problem: a cautious searcher converts losses into ties, not wins.

### 5.7 Yang et al. 2021 (IEEE Access), hierarchical MCTS

- Two searches per move: main MCTS on win/loss, then a sub-task MCTS
  (evade / attack / balance chosen by conditions); combine with
  argmax(P_main + w*P_sub) only if KL(P_main || P_sub) exceeds a threshold.
- Feature-based action filters (on flame, near bomb, stuck, bomb near enemy,
  closest bomb/agent distance).
- ~70% win vs 3 SimpleAgents FFA after long training (20M+ episodes);
  vanilla MCTS/A2C/A3C below 40%. Weak evidence: few details, figures only.
- Also states the 2018 FFA preliminary was won by Gong's FSM tree-search agent
  and that eisenach (2nd 2018) searched to depth 2.

### 5.8 Zhou et al. 2018 (FDG), hybrid agent: extra details

- Evade trigger: bomb counts as dangerous only if tick < 5 + 2*bomb_count
  (bombs around the agent); this alone made the heuristic agent more
  aggressive than SimpleAgent.
- Attack score = 100*(1 - safe empty area / flood-fill area within radius 2)
  against a randomly moving target; evade score = 100 - sum over threatening
  bombs 25*(11-tick)/10.
- Search moves pruned if they lead to immediate death or no state change.
- Measured cost: 1 ms per step, 2 ms per state copy (i7-6700HQ).

## 6. Bomberman-family and adjacent work

| Work | Setting | Relevance |
|---|---|---|
| Kowalczyk et al. 2022, ICAART, 2203.09608 | Hypersonic, 2-4p FO | high, see 5.5. In plan (headline only) |
| CodinGame Hypersonic forum postmortems, forum.codingame.com/t/hypersonic-feedback-strategy/2067 (not peer reviewed) | Hypersonic | 4th: iterative deepening DFS, opponents' bombs as "fake bombs" placed on turn 1. 6th (reCurse): A* over macro actions, Voronoi territory, 3-turn "leash" suicide filter, "losing a lot more to poor score than death". 21st: Monte Carlo ~200k simulated turns, pessimistic "enemy bombs whenever it can" for 5 ms then fallback. 25th: "block risky moves, not calculate everything based on the assumption the opponent would do the said moves". 3rd (Kimiyuki): beam depth 7-8, weak opponent handling, "often killed by others". |
| Kormelink, Drugan, Wiering 2018, ICAART, doi 10.5220/0006556403550362 | Bomberman, MLP Q-learning | low (exploration strategies) |
| Goulart et al. 2019, ICEC, doi 10.1007/978-3-030-34644-7_10, hal-03652029 | Unity Bomberman | low (IL + PPO) |
| Genetic Programming and Coevolution to Play Bomberman 2023, EvoApps, doi 10.1007/978-3-031-30229-9_49 | Bomberman | low, not read (paywalled) |
| Beating Bomberman with AI 2018, ENIAC, doi 10.5753/ENIAC.2018.4430 | NES Bomberman | low (behaviour tree + pathfinding) |
| Den Teuling 2011 (BSc), Laschet 2012 (BSc), Kang 2012 (BSc), Wittlinger 2013: MCTS for Tron, Maastricht, project.dke.maastrichtuniversity.nl/games/listBsc.htm | 1v1 simultaneous-move grid game | medium: the closest well-studied 1v1 simultaneous-move analog; Lanctot et al. 2013 "MCTS for Simultaneous Move Games: A Case Study in the Game of Tron" (S2 CorpusId 2516678) |
| Bošanský, Lisý, Lanctot, Čermák, Winands 2016, "Algorithms for computing strategies in two-player simultaneous move games", AIJ, doi 10.1016/j.artint.2016.03.005 | general 2p simultaneous | medium: exact backward induction / double-oracle alpha-beta for simultaneous moves; not read |
| Lisý et al. 2013, "Convergence of MCTS in Simultaneous Move Games", NeurIPS, 1310.8613 | theory | decoupled UCT is not guaranteed to converge to Nash; Hannan-consistent selectors (Exp3, regret matching) are. Not read beyond abstract |
| Baier & Kaisers 2020, "Opponent-Pruning Paranoid Search" (FDG) and "Guiding Multiplayer MCTS by Focusing on Yourself" (CoG) | multiplayer | low for 1v1 |

## 7. Theses and student work

| Thesis | Level, place, year | Content | Relevance |
|---|---|---|---|
| Liebeskind & Wehner, "Using Reinforcement Learning to Play Bomberman" (file BA18_...pdf) | BSc, ZHAW, 2018 | DQN/double-DQN on Pommerman; could not build a multi-agent-capable agent in time | low |
| ZHAW PA18 "Using PPO to play Bomberman" | project, ZHAW, 2018 | URL returned HTML, not read | UNVERIFIED |
| Menth, "Anwendung von RL Algorithmen basierend auf einem kooperativen Multi-Agenten Szenario" | MSc, FernUni Hagen, 2023 | VDN, QMIX, VDAC on Pommerman team; all lost to rule-based teams | low (negative result for MARL) |
| Sun, "Environmental Curriculum Learning ..." | MSc, UIUC, 2020 | helper features removed over training; Pommerman used to illustrate | low |
| Eisel, "Phase Specific Learning in Pommerman" | BSc, TU Darmstadt, 2024 (co-sup. J. Weil) | listed on aiml.informatik.tu-darmstadt.de/people/jczech; no PDF found | UNVERIFIED content |
| Toparlak, "Collaborative Multi-Agent Perception in Pommerman" | BSc, TU Darmstadt KOM (sup. J. Weil), year not stated | learned radio communication | low |
| TU Darmstadt AI lab course "Creating an Agent to Play Pommerman" | WS 2021/22 | course, no public results | n/a |
| Czech, "Advancing AlphaZero: Enhanced Search, Modern Architectures, and Games with Hidden Information" | PhD, TU Darmstadt, 2026, doi 10.26083/tuda-7786 | OpenAlex full-text hit for Pommerman; likely includes the Know-your-Enemy work. Not retrieved (TUbiblio, no PDF link) | UNVERIFIED |
| Adeel, MSc AI thesis "Probabilistic Model-Based RL Using the DNC" | MSc, 2018 (adeel.io/MSc_AI_Thesis.pdf) | Pommerman team variant, DNC world model | low; download failed |
| "Aplicação de Aprendizado por Reforço no Jogo Pommerman" | thesis (Brazil), 2018, Zenodo doi 10.5281/zenodo.21924255 | RL | low; download returned HTML |
| "Transformer-Based Opponent Modeling in Pommerman" (search snippet) and diva2:1987589 "Adaptive Reinforcement Learning in Multi-Agent ..." | MSc, Swedish university (DiVA) | Decision Transformer for opponent modelling | UNVERIFIED: PDF download stalled, DiVA blocks bots |
| Player modeling for DDA in top down action games | Northeastern, 2019, doi 10.17760/d20335162 | uses Pommerman as domain | low, not retrieved |
| Emerging communication between competitive agents | Univ. de Montréal, 2019 | 1 Pommerman mention | not relevant |
| Unibo "Agent Speak Pommerman" course project, apice.unibo.it/xwiki/bin/view/Courseproject/PommermanMas | course project | BDI agents | low, not read |
| Prior JKU repos | see plan doc | | |

No Pommerman or Bomberman thesis was found at Maastricht, Utrecht, Delft,
Leiden or Groningen (web search, Maastricht BSc list checked directly).

## 8. Ranked: most relevant to us

1. **Görög 2024 write-up** (osf.io/6ty43): the strongest known Pommerman agent,
   now with author-stated design rationale; anti-draw rules map directly onto
   our draw = 0 scoring; fidelity-over-cleverness lesson.
2. **Osogami & Takahashi 2019** (1902.10870): min-for-self / average-for-
   opponent aggregation, survivability counting, pessimism tuned by self-play,
   pessimism-vs-ties trade-off measured.
3. **Kowalczyk et al. 2022 + Hypersonic postmortems**: closest FO 1v1-capable
   design with a full evaluation function, survivability/kill tests and
   ablations; "filter risky moves, don't predict" lesson.
4. **Weil et al. 2023** (2305.13206): quantified that worst-case opponent
   expansion makes play defensive and drawish vs real SimpleAgent, while an
   opponent-model search wins more; RL passivity; SimpleAgent seat dependence.
5. **Boney et al. 2021** (2012.12186): FDTS + decoupled Thompson sampling as a
   cheap, shaping-free simultaneous-move baseline worth A/B testing against
   max-min.
6. **Zhou et al. 2018** (FDG): won the 2018 FFA prelim with FSM + local search;
   attack "trap score" and evade danger threshold are cheap features.
7. **Perez-Liebana et al. 2019** (AIIDE): MCTS vs RHEA behaviour, suicides,
   linear heuristic weights; cautious search ties a lot.
8. **Bošanský et al. 2016 / Lisý et al. 2013 / Tron MCTS theses**: theory and
   practice of 1v1 simultaneous-move search (backward induction with matrix
   games at nodes; convergence caveats for decoupled UCT).
9. **Yang et al. 2021** (IEEE Access): hierarchical sub-task search; weakly
   reported.
10. **Gao et al. 2019 / Borealis 8x8 1v1 line**: action filter and the
    suicide statistics; the only 1v1 Pommerman results (RL).

## 9. Implications for our plan (proposals, not decisions)

- Keep max-min for safety, but do not use pure worst case for value: adopt
  the "min for own survival, average (or opponent-model) for opponent
  outcome" pattern that both 2018 and 2019 winners converged on
  independently, and tune the pessimism level against our opponent zoo for
  win rate, with ties counted as failures.
- Build Görög-style anti-deadlock in from day one: repetition penalty
  (state equal to t-6, t-12), patrol behaviour when nothing is visible, and
  deterministic tie-breaking; measure draw rate as a first-class metric.
- Add Hypersonic-style first-move pruning: remove unsurvivable first moves
  (BFS survivability) and force immediately winning moves; this is cheap and
  was the largest single ablation gain after opponent prediction.
- Opponent prediction by running our own (cheaper) search for the opponent
  with us static is a proven alternative to full joint-move branching.
- A/B candidate: FDTS with decoupled Thompson sampling at the root/opp nodes.
- Power-up value should be concave (Hypersonic weights), and early pickups
  time-discounted (Görög), which also serves the power-up tiebreak.

## 10. Not accessible / UNVERIFIED

- "Pommerman & NeurIPS 2018" (Springer chapter, doi 10.1007/978-3-030-29135-8_2):
  closed access; the claim "eisenach = minimax depth 2" rests on 2305.13206
  and Yang et al. citing it, plus Görög's own statement that he was 2nd in
  2018.
- Pommerman2019 OSF record osf.io/mv87j: no PDF in OpenAlex; probably the
  same as osf.io/6ty43 (UNVERIFIED).
- Swedish DiVA thesis on transformer opponent modelling: not read.
- Czech PhD thesis (TUbiblio 160820): not read.
- Paywalled abstracts only: ISCAS 2021 APF, MLBDBI 2021 DQN, ICFEICT 2021
  adaptive MCTS, EvoApps 2023 GP Bomberman.
- Google Scholar not queried programmatically.

## 11. Open questions

- Which Görög anti-deadlock rules matter in 1v1 FO (his were tuned for 2v2
  PO with radio)? Needs our own ablation.
- Does the "average for opponent" rule still win when the opponent is a
  search agent rather than a SimpleAgent variant? The literature only
  measured it against 2018 competitors.
- Is Thompson sampling's advantage in Boney et al. specific to binary,
  unshaped rewards? Our leaf values are shaped scores.
- Exact simultaneous-move solving (Bošanský 2016) at shallow depth: is a 6x6
  matrix game per node affordable in Python at our node rates? Not answered
  by any Pommerman paper.

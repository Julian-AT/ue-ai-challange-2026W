## Recommendation

Build a **simultaneous action search with a timed survival solver and a small beam search**. At the current turn, evaluate our action against every legal opponent action as a joint move. Search more deeply only for the strongest candidates, then extend each candidate through known bomb explosions with a survival check.

This fits the two player game: the root has at most 36 action pairs, compared with 1,296 in the four player competition setting described in the 2018 research. It also directly addresses the course scoring: winning dominates, draws score zero, and power-ups matter after win chances.

## Rules that affect the design

- The engine resolves all agents’ moves together. It calculates destinations and handles collisions before moving agents; bombs then tick and explode, including chain reactions. Agents move before explosions are applied, so a move on the detonation turn can escape. ([forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:167>), [forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:429>), [forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:438>))
- A newly placed bomb starts with `DEFAULT_BOMB_LIFE + 1`; the engine ticks bombs during that same step. Blast rays stop at rigid walls, hit and stop at wood, and chain-trigger bombs. Flames persist into later steps. ([characters.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/characters.py:49>), [forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:450>), [characters.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/characters.py:140>))
- Kicking changes bomb positions and can change which escape routes remain open. It belongs in the exact simulator and tactical safety calculation, rather than a static danger map. ([forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:291>))
- Power-ups are placed under wood and become visible only after the wood is destroyed and its flame clears. The observation includes the visible board, bomb maps, flame map, and our own inventory fields. It does not expose hidden power-ups, bomb ownership, or our `picked_up_items` count. Track pickups from board changes, and use estimates for items still under wood. ([utility.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/utility.py:159>), [forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:507>), [forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:547>))
- The engine treats a game with more than one agent still alive at the step limit as a tie. That matches the course rule that draws earn neither player a point. ([forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:590>), [forward_model.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:608>))
- `SimpleAgent` pursues nearby enemies, power-ups, and wood while avoiding some bomb danger. The very simple agent uses a danger map and BFS. The MCTS starter uses random rollouts of depth four, leaving too little horizon to reliably see an ordinary bomb explode. Its observation-to-state conversion also documents approximations around flames, inventory, bomb ownership, and hidden items. ([simple_agent.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/agents/simple_agent.py:51>), [very_simple_agent.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/student_agents/very_simple_agent/very_simple_agent/very_simple_agent.py:35>), [mcts.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/student_agents/heuristic_agent/heuristic_agent/mcts.py:32>), [game_state.py](</Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/student_agents/heuristic_agent/heuristic_agent/game_state.py:9>))

## Prior art and what transfers

The NeurIPS 2018 competition was a four player, partially observed, 2v2 game. The first and third place agents used a limited branching search with pessimistic future scenarios, extending tactical evaluation toward distant bomb events. The second place agent pushed search depth with a C++ implementation. The course’s one versus one full observation game differs, but the event-aware pessimistic search idea transfers well. [Osogami and Takahashi’s paper](https://proceedings.mlr.press/v101/osogami19a.html)

The 2019 NeurIPS event was **Pommerman Year 2: Radio**, a partially observed team competition with communication. That work is less directly applicable here because this tournament has no teammate or radio channel. [NeurIPS competition listing](https://nips.cc/Conferences/2019/CompetitionTrack)

Learning can work in Pommerman: Skynet placed second in the 2018 learning-agent category using deep reinforcement learning, reward shaping, curriculum learning, and action pruning. That is a substantial training setup, though, and does not make a raw DQN policy the best fit for a 500 ms CPU-only turn. [Skynet paper](https://arxiv.org/abs/1905.01360)

The closest related game result is the authors’ Hypersonic study. In their 1v1 experiments, beam search beat their MCTS and evolutionary agents by large margins; their agent also placed first on the CodinGame leaderboard. It is a different game and implementation, so I would take this as evidence for testing beam search, not a promised Pommerman win rate. Their emphasis on pruning states that cannot survive is especially relevant. [Hypersonic study](https://jakubkowalski.tech/Publications/Kowalczyk2022DevelopingASuccessful.pdf)

Battlesnake’s official rules also resolve moves simultaneously. Its useful lesson is to reason about joint action outcomes; its collision and survival mechanics are different, so its game-specific tactics do not transfer. [Battlesnake rules](https://docs.battlesnake.com/rules)

## Proposed agent

### State and simulator

Use the repository’s `ForwardModel.step` as the behavioral reference. Start with a two-agent wrapper and the lean state copy already measured at about 24 μs per step on the M4 Pro. If profiling justifies it, optimize state copies or hot paths while preserving the engine’s movement, collision, kick, bomb, and flame ordering. Keep the agent in Python with the permitted packages; omit Torch.

Represent uncertain enemy attributes explicitly. The observation does not report enemy ammo, kick ability, bomb ownership, or pickup count. Track what can be inferred from observed actions and items. For unknown values, use conservative estimates rather than treating our estimate as fact.

### Search

1. **Find a safe fallback first.** For each legal action, use the exact transition and a space-and-time BFS to determine whether there is an escape route through currently visible bomb chains and flames. This is a guarantee only for hazards and opponent actions represented in the forecast; a future bomb can create a new threat.
2. **Build the root joint-action matrix.** Simulate every legal `(our action, opponent action)` pair together. There are at most 36 pairs. Do not model this as though the opponent sees our chosen move and reacts afterward.
3. **Search selectively.** Rank the root choices by survival, attack potential, and progress. Run a small beam search for the strongest candidates, branching our legal actions against a portfolio of opponent policies. Extend leaves through the next known bomb explosions with a pessimistic event forecast, following the useful idea from the 2018 agents.
4. **Choose a robust root action.** Score each joint outcome, then use a small regret-matching matrix solver to choose a mixed strategy. Sampling from the resulting policy makes the bot less predictable than always choosing the same best action.

Use three opponent styles in the portfolio: a cautious survival and power-up seeker, a baseline-style wood and enemy pursuer, and a tactical attacker that tries to trap or restrict our escape. Update their weights from observed actions over the game. Keep their simulated action based on the state before that turn’s move, consistent with simultaneous play.

### Evaluation and objectives

Use a lexicographic objective, implemented numerically with wide score gaps:

1. Win, then draw, then loss, with terminal outcomes dominating all heuristic terms.
2. Survive through visible bomb events; reward states with more escape options and penalize states with no timed route.
3. Improve the chance of trapping or eliminating the opponent, including reducing their safe exits.
4. Collect power-ups and clear wood that opens paths or may reveal items.
5. Prefer useful positioning and forward progress over loops.

Give points for collecting power-ups, but keep those points far below the value of a win. As the step cap approaches, reward actions that create real attacking chances or break a stalemate. Do not reward aimless aggression: a self-elimination that leaves the opponent alive is a loss.

Maintain a short history of positions and repeated board situations to discourage oscillation. The main anti-draw mechanism should be progress toward attacks and opening the board, rather than a large arbitrary penalty for staying alive.

### Time and learning

Set an anytime deadline around 350 ms, leaving 150 ms of the 500 ms limit for variance and return overhead. Keep the safe fallback ready before search begins. Stop expanding when the deadline or a calibrated transition budget is reached; never let a late search iteration prevent returning an action. Measure latency on the tournament’s i5 CPU, especially at states with many bombs and kicks. The M4 measurement is useful for development, but it does not establish i5 worst-case latency.

Do not run a neural network during play. The provided DQN has a small CNN, but it adds memory and inference cost without replacing the need for exact tactical safety. Offline learning can still help: use self-play and the provided agents to tune the beam score, opponent-model weights, and policy parameters. Keep the submitted logic small enough to explain and fit comfortably under the zip and RAM limits.

## Alternatives, ranked

1. **Pessimistic event search plus selective beam search:** my choice. It combines exact root simultaneity, explicit survival, and enough strategic search to avoid a purely reactive policy.
2. **Beam search without joint root evaluation:** cheaper and likely stronger than untuned MCTS, but risks choosing actions based on an unrealistic opponent sequence.
3. **Handwritten danger map plus BFS goals:** fast and explainable, and a good fallback. It can miss timing interactions, chain reactions, kicks, and opponent moves.
4. **MCTS template:** reject as shipped. Four-step random rollouts do not reach ordinary bomb detonation and spend work on weak action sequences.
5. **DQN policy alone:** reject as the primary agent. It needs extensive training against diverse opponents and can still choose an unsafe action without a separate safety layer.
6. **Pure minimax to bomb detonation:** reject as infeasible. It grows too quickly, and opponents do not need to choose a single worst response every turn.

## Risks and experiments that could disprove this design

- **Simulator mismatch:** a single mismatch in action ordering, bomb timing, flame lifetime, kicks, or chain reactions invalidates search results. Compare the search simulator against the official forward model on at least 100,000 reachable states and legal joint actions. Any mismatch blocks the design.
- **Unsafe safety check:** on a corpus of states with visible bombs and no new opponent bomb placement, if a safe route exists, the selected move should survive the known events at least 99.9% of the time. Test kicks and simultaneous movement separately.
- **Timeouts on the old CPU:** require p99 action latency below 400 ms and no measured call above 500 ms on a stress set. If not, reduce branching or optimize the simulator before tuning strategy.
- **Weak tournament performance:** play at least 500 paired games per opponent against SimpleAgent, very simple, heuristic MCTS, DQN, and policy variants. Require the portfolio win rate’s 95% confidence lower bound to exceed 50%, draw rate below 10%, and no baseline matchup below 45%. Failure means the current value function or opponent portfolio is not strong enough.
- **Opponent modelling adds no value:** compare against the same search with one fixed opponent policy. If the portfolio does not improve held-out win rate by at least 3 percentage points, remove or redesign it.
- **Draw avoidance causes reckless losses:** measure win, draw, and loss separately as the turn cap approaches. Reject any tuning that lowers draws by raising losses more than it raises wins.

## Build plan

1. **Rule fidelity:** implement the state adapter, joint action transition, and timed survival search. Verify parity against the engine, including bomb chains, flames, collisions, and kicks.
2. **Competitive baseline:** add root joint-action evaluation, attack and wood targets, power-up accounting, and the fallback. Measure against all supplied agents.
3. **Selective search:** add the beam and pessimistic event tail, then the opponent policy portfolio and regret matching. Tune with paired seeds and mirrored starts.
4. **Tournament hardening:** measure i5 latency and peak memory, stress test dense bomb states, test step-cap behavior, package under 20 MB, and prepare a short oral explanation of the simulator, safety check, and action matrix.

Context7 MCP was not exposed among this session’s tools. I used the permitted local framework source and primary research sources directly. I did not inspect `docs/`.
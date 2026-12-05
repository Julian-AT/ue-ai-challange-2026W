# Cross-critique

I concede three weaknesses in round 2: the sampled root mixture had no direct tournament evidence, the fixed five-type opponent portfolio was too elaborate for one game per opponent, and the four-ply beam was an ambitious default. I would keep all three as ablations, not as the first version.

The tournament-lens proposal has useful evidence that safety matters: its statue results show template agents can die without being attacked, and it reports short games against templates. But the MCTS results have only 24 games per matchup, and the experiment script is outside the workspace, so those results support a hypothesis, not a field-wide win-rate claim. The measured results and their limits are in [Claude’s tournament proposal, §1.2](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/council/claude-tournament-r1.md:53).

The most important correction applies to both proposals: **`ForwardModel.step` is not exact when fed only an observation.** The framework keeps hidden items separately from the visible board, reveals them when flames expire, and increments item counts on pickup. The observation does not expose that hidden inventory or a pickup counter. The template’s own state converter documents this limitation. So using the framework transition is exact only with a complete state or an explicit belief over hidden state, not “exact by construction” from an observation. See [game_state.py:9](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/student_agents/heuristic_agent/heuristic_agent/game_state.py:9), [forward_model.py:143](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:143), [forward_model.py:429](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:429), and [forward_model.py:547](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:547).

## Disputed choices

### (a) `ForwardModel.step` versus a lean simulator

**Concede:** Claude is right to use the framework implementation as a correctness reference. It encodes subtle collision, kick, bomb, and death ordering. But the tournament proposal overstates its accuracy from live observations; the simulator cannot reconstruct hidden item state exactly. It also mutates its input state, so search needs careful copies. The strength proposal’s fully fuzzed lean simulator is the right direction, but its parity and speed are proposed gates, not results from this workspace.

**Defend:** Use `ForwardModel.step` as a differential oracle on complete or synthetic states, and use a compact simulator for search only after parity testing. The framework’s movement resolution, bomb ticking, chain reactions, and post-move deaths are explicit in [forward_model.py:167](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:167), [forward_model.py:291](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:291), [forward_model.py:438](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:438), and [forward_model.py:488](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:488). Model hidden items as uncertainty in search, and do not call the resulting rollout exact.

### (b) Root rule: max-min, robust LP, or min plus model expectation

**Concede:** My round 2 `ρ = 0.35` and sampling from the LP solution were arbitrary. Randomization may reduce predictability, but evidence from other games does not establish that it improves this tournament. Claude’s deterministic recommendations have some supporting evidence, though it also comes from different settings.

**Defend:** Pure max-min over every strategic outcome can reject useful attack or item opportunities because of a reply that a real opponent is unlikely to choose. The robust matrix idea remains useful as a way to balance worst-case and expected value. I would use a **deterministic** action chosen by a modest blend, `(1−β) min_b Q[a,b] + β E_q[Q[a,b]]`, with hard safety checks still worst-case. This borrows Claude strength’s backup rule while retaining the round 2 concern about model error. Test it against pure max-min before setting β. Claude strength also proposes pruning replies that “kill only the opponent” because they “can only raise our min”; that is not valid for its `E_q` term unless their probability is handled explicitly. See [strength proposal, §1.5](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/council/claude-strength-r1.md:168).

### (c) Opponent model: none, `τ/σ`, or five-type posterior

**Concede:** The five-type posterior and fixed priors were too specific. The manual says a fresh agent object is constructed before each game, so there is no instance-level learning across opponents. The model priors and action likelihoods had no local calibration. See [the course manual, p. 5](/Users/julianschmidt/Developer/ue-ai-challange-2026W/AI_challenge_Manual.pdf#page=5) and [round 2, §3](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/council/codex-r2.md:38).

**Defend:** A fresh object does not prevent learning within a game: the agent receives repeated turns, and the local framework exposes the opponent’s position and observed bombs, though not the opponent’s private ammo, range, or kick stat. See [forward_model.py:547](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:547). Claude strength’s low-dimensional `τ/σ` model is more plausible than five discrete types, but its online likelihood fit can still confuse deliberate Stop actions with timeout-generated Stops. I would allow a conservative per-game model for offense only, shrink it toward a broad prior, and never use it to certify safety. Compare it with no model.

### (d) Search: depth 2 when close, iterative deepening, or four-ply beam

**Concede:** Round 2’s global beam width and four-ply target were unmeasured, and a beam can prune the one tactical reply that matters. Claude tournament is also right that the full joint action matrix is a useful root backbone. Its claim that a short-horizon BFS reaches every useful item and bomb spot is unsupported on longer, wood-blocked paths.

**Defend:** One-ply search plus a bomb survival forecast does not model a later opponent bomb or kick. A full joint depth-2 search when agents can interact is a reasonable next step. I favor Claude strength’s iterative deepening for fallback safety, but not Sequential Halving as a default: with few deterministic root actions, incomplete evaluation and elimination can bias the answer. Finish each compared root layer before going deeper. Keep a longer own-move beam for distant goals as an optional extension, not a requirement. The framework confirms that simultaneous conflicts and kicks require joint transitions; a reachability forecast alone does not capture those choices.

Both Claude designs also overstate safety if their forecast stops new opponent actions after the searched plies. Their survivability scores are conditional on modeled hazards, not a guarantee against future bombs. Claude tournament states that limitation in its [safety design](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/council/claude-tournament-r1.md:176).

### (e) Loss weight and draw handling

**Concede:** Round 2’s `win=+1, draw=0, loss=−1` is a point-differential surrogate, not the course’s stated score. The manual awards a point to the winner and zero points for a draw, with items as the secondary criterion. The framework’s internal rewards are not identical to that tournament score: its 1v1 reward code returns `+1/−1` for a winner and loser, and `−1` for both at the step cap. See [the course manual, p. 8](/Users/julianschmidt/Developer/ue-ai-challange-2026W/AI_challenge_Manual.pdf#page=8) and [forward_model.py:645](/Users/julianschmidt/Developer/ue-ai-challange-2026W/pommerman_students/pommerman/forward_model.py:645).

**Defend:** A loss can still be worse than a draw in a group because it awards a competing agent a point. But that penalty depends on the group-ranking objective, so neither `−1` nor Claude strength’s `λ=1` is established. Use `win=+1`, `draw=0`, `loss=−λ`, with `λ` tuned against simulated group advancement. Keep draw contempt at zero unless evidence shows a nonterminal draw penalty helps. Item value should be secondary and bounded: the item posterior is only approximate because items can be hidden, collected unseen, or destroyed. The round 2 estimate of `+0.001` per item is no better established than the other hand-set weights.

### (f) Deadline

**Concede:** Claude tournament’s 250 ms guard is a reasonable conservative setting, but the code does not establish that exact budget. Claude strength’s 300 ms search and 380 ms hard stop, and round 2’s 330/400 ms limits, are also estimates.

**Defend:** The manual states a 500 ms move limit on an i5-6400, while the exact enforcement mechanism remains unknown. See [the course manual, p. 7](/Users/julianschmidt/Developer/ue-ai-challange-2026W/AI_challenge_Manual.pdf#page=7) and the [completeness critic, §1.3](/Users/julianschmidt/Developer/ue-ai-challange-2026W/docs/research/completeness-critic.md:103). Use a 350 ms search target and 400 ms hard stop, checked during search, with a legal fallback ready before deepening. That preserves margin under the stated 500 ms limit without treating an unmeasured slowdown estimate as fact.

### (g) Offline tuning

**Concede:** Round 2’s local-outcome logistic model, SPSA/CMA-ES, and neural-network follow-up was too broad for an initial plan. Claude strength’s TreeStrap teacher search and multi-stage tuning pipeline has large unverified compute estimates and risks teaching the leaf evaluator the same biases as its search teacher.

**Defend:** Tune a small set of interpretable weights and search parameters using paired boards, swapped seats, and held-out opponents. Optimize tournament-format group advancement, recording wins, losses, draws, items, self-kills, and timeouts. CMA-ES or SPSA are both candidates; choose by measured efficiency. Keep local-outcome regression as a later warm start, and defer TreeStrap and a play-time network until outcome-based tuning plateaus. The proposals’ estimates are not comparable until run on the target CPU.

## Revised design, changes from round 2

- **Simulator:** use `ForwardModel.step` as a parity oracle; search with a compact full-rules simulator after differential tests. Represent hidden items as scenarios or beliefs.
- **Root:** preserve worst-case safety, but default to a deterministic min-plus-model expectation score with a small, uncertainty-shrunk `β`. Drop root sampling as the default. Keep the robust LP and pure max-min as experimental arms.
- **Opponent model:** remove the five-type posterior. Permit a small, per-game `τ/σ` policy estimate for offense only after enough observed actions; otherwise use the prior.
- **Search:** complete the full root matrix, then iteratively deepen joint search to depth 2 when interaction is close. Preserve the last fully completed result. Defer the four-ply beam until it proves useful at equal wall time; keep goal planning for items, wood, and approach.
- **Scoring:** use `+1` for a win and `0` for a draw; treat loss as `−λ`, with `λ` tuned by group-advancement simulations. Keep item tiebreak value secondary and avoid a blanket draw penalty.
- **Timing and tuning:** target 350 ms, hard stop at 400 ms. Tune a small parameter set on paired, seat-swapped tournament simulations; hold out opponents.

## Single best experiment

Run one preregistered, equal-wall-time factorial tournament on a parity-checked simulator: compare **three root rules** (pure max-min, deterministic min-plus-model expectation, robust LP) against **three search layers** (root plus survival forecast, depth-2 when close with iterative deepening, four-ply selective beam). Use paired boards, alternate seats, and include the template agents plus held-out passive, aggressive, and safe opponents. Report W/L/draw, self-kills, items, timeouts, and bootstrapped probability of winning a five-agent group.

That experiment directly tests whether the more complex root and search choices improve placement, while the shared simulator and budget keep the comparison interpretable.
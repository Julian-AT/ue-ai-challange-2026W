# Council round 2: cross-critique (Claude, tournament lens)

Date: 2026-12-05. Critiques `council/claude-strength-r1.md` (STR) and
`council/codex-r2.md` (CDX2), and revises my `council/claude-tournament-r1.md`
(TR1). Short names for research reports as in the critic (CRIT, LOC, GOR,
DOCK, ARX, ADJ, LRN, GH). `FW/` = `pommerman_students/pommerman/`,
`SA/` = `pommerman_students/student_agents/`.

## 0. New measurements this round (I ran these; M4 Pro, Python 3.12)

Scripts in `/private/tmp/claude-501/s/701272290349/scratchpad/tournament/`
(scratch, read-only use of the framework).

**M1. Cost of a `ForwardModel.step`-based joint tree** (`bench_tree.py`).
200 "contact" states (agents within Manhattan distance 6) sampled from
VerySimpleAgent vs SimpleAgent games, state built from the env's internal
objects with `items = {}`, lean copy (board copy, `copy.copy` of `Bomber`,
fresh `Bomb` and `Flame` objects) plus `FM.step`. Legal-move pruning: Stop
duplicates dropped (walls, wood, bombs without kick, Bomb without ammo or on
a bomb). Transitions only, no leaf evaluation.

| Tree | transitions per state (mean) | us per transition | median | p95 | max |
|---|---|---|---|---|---|
| joint depth 1 | 19 | 21.9 | 0.4 ms | 0.7 ms | 1.1 ms |
| joint depth 2 (all a1, b1, a2, b2) | 378 | 22.4 | 7.4 ms | 18.5 ms | 29.3 ms |

At the critic's 3.4 to 3.5x factor: depth 2 costs about 26 ms median, 65 ms
p95, 103 ms worst on the i5 (extrapolation, UNVERIFIED). Leaves add an
agent-free timeline (cached per bomb set) and two bitboard floods; at LOC
5.2's 3 us per 13-tick escape check that is roughly 2 to 5 ms more on the
M4. **Full joint depth 2 is affordable with the framework's own step.**

**M2. How often a trivial fast path applies** (same run). A joint transition
is "trivial" when no bomb is moving, the two agents' targets differ, neither
targets the other's current cell, and neither moves onto a bomb. Then
phases 3 to 7 of `FM.step` (bomb intents, crossings, same-target fixed
point, kicks, second fixed point; LOC 1.3) do nothing. Fraction trivial:
**91.5% at depth 1, 88.5% at depth 2.**

**M3. Template MCTS wall time at its shipped 0.45 s** (`overrun.py`, TR1):
median 455.8 ms, max 470.8 ms. The post-loop and per-rollout overhead
reached 20.8 ms on the M4 for a trivial anytime loop, about 70 ms at 3.4x.

**M4. Toy group-stage Monte Carlo** (`group_mc.py`, 200k groups). Five
agents, one game per pairing, ranking by points then a noisy item total.
Field model (assumed, not measured): one strong safe rival (wins 0.60, loses
0.05 against each weak agent), three template-like agents (0.45 / 0.45
among themselves). Our policy varies:

| Our policy vs weak (W, L) and vs strong (W, L) | P(1st) | P(top 2) |
|---|---|---|
| safe: (.75, .02), (.15, .03) | 0.583 | 0.832 |
| trade 1:1, +0.10 W for +0.10 L everywhere | 0.664 | 0.877 |
| trade 2:1, +0.10 W for +0.05 L everywhere | 0.694 | 0.900 |
| trade 1:2, +0.05 W for +0.10 L everywhere | 0.600 | 0.837 |
| trade 1:1 only vs the strong rival | 0.590 | 0.845 |

Under this field model, converting draws into wins pays even at one extra
loss per extra win, and is neutral against the direct rival. This
contradicts my own TR1 argument (section 3, "a loss is a swing of one point
to a direct rival"); see 2(e).

## 1. Critique of STR (Claude, max-strength lens)

1. **The central cost argument is wrong (STR 2 item 5, 5.1 item 1).** STR
   says that with `FM.step` "a 10-step scenario rollout per leaf costs about
   0.8 ms, so only about 370 leaves fit: Layer A only", and that the lean
   simulator "is the precondition for any depth". No proposal runs the
   scenario rollout with `FM.step`: the leaf timeline is agent-free and
   lean in STR itself (1.1, "Agent-free bomb timeline"), in TR1 (2.3) and in
   hakozaki (DOCK 3.4). Only the joint plies need full rules, and M1 shows a
   full depth-2 joint tree with `FM.step` at 7.4 ms median, 29 ms worst on
   the M4. The lean full-rules simulator buys Layer C and wider budgets, not
   Layer B.
2. **The Round 1 plan is not credible.** S0 (STR 3) puts a full-rules
   bitboard simulator with 10^6-transition fuzzing, a tracker, a
   time-indexed filter and a planner before 07.12.26, two days from now.
   Its own fallback ("the template with our filter in front") would ship
   template MCTS, which M3 and TR1 1.2 show to be draw-prone and to die in
   8 and 11 of 24 games against the BFS templates.
3. **`sigma` (excess Stop) is justified by a timeout effect that M3 does not
   support.** STR 1.6 says it "catches the template MCTS's timeouts on the
   i5". Template overruns are a tail effect (M3), so the Stop rate of real
   template opponents is near their policy's own Stop rate.
4. **Kill certificates with `k_opp = 2` can be false positives** (STR 1.3,
   1.7 term 2: +60 for `S_opp = 0`). Assuming we body-block the opponent
   within 2 steps while our own plan moves elsewhere certifies kills that
   are not forced. At +60 on a +100 win scale, false certificates pull the
   agent into attacks it cannot finish. Needs a precision gate: P(opponent
   dies within 15 steps | certificate) >= 0.5 against the zoo, else lower
   the weight or require the certificate at depth 2.
5. **SAFE with `k_self = 3` may empty the action set in contact.** Body
   blocking within 3 steps of an adjacent opponent removes most corridor
   escapes. STR has the right fallback ladder (1.4) but no metric for how
   often it fires. Add: fraction of contact turns with no SAFE action
   <= 5%, else lower `k_self` in contact.
6. **Parameter count and pipeline size.** Ten evaluation terms, two
   pessimism levels, a time-ramped `S_th`, `R_int`, `beta`, `lambda`, `tau`,
   `sigma`, plus Texel, TreeStrap (depth-3 teacher, about 6 h) and 36 h of
   CMA-ES. Every stage is gated, which is good, but the interview has to
   explain all of it, and noisy CMA-ES over ~10 coupled parameters at 240
   games per candidate (SE about 3 points of win rate) will mostly fit
   noise. TreeStrap's teacher is a pessimistic depth-3 max-min; regressing a
   linear evaluation onto it teaches pessimism, not tactics.
7. **Territory (term 3)** is a Tron transfer whose premise (cells stay
   claimed) does not hold where wood burns and flames come and go. It costs
   a simultaneous BFS per leaf. Keep it out until an ablation shows value.
8. **Verified:** the Osogami Table 2 numbers STR uses are correct
   (`osogami_1902.10870.txt:526-538`: hakozaki vs eisenach 490/139/371,
   dypm vs eisenach 492/403/105), but they are 2v2, partially observable,
   100 ms; STR's "floor of SMS is the 2018 winner's decision rule" is fair
   only as a design statement, not a strength estimate.
9. **Good ideas I adopt:** double death scored above dying alone
   ("take them with me", STR 1.4 and 1.7: -25 vs -100); Stop last in
   ties; `gc.collect(0)` at the start of the next call; leaf budgets in
   counts for reproducible tuning; per-turn cost prediction before starting
   a layer.

## 2. Critique of CDX2 (Codex, revised)

1. **Five-type posterior (CDX2 3).** Each type is a policy we must write
   and run every turn. "Template-MCTS-like mover" cannot be run inside the
   budget (the real one uses 450 ms), so it becomes a hand imitation of an
   agent whose behaviour is stochastic. A fixed likelihood of 0.80 for the
   type's chosen action is misspecified for stochastic agents (SimpleAgent
   picks random directions, LOC 3; VerySimpleAgent ends in `random.choice`,
   `SA/very_simple_agent/very_simple_agent/very_simple_agent.py:79`). With
   one game per opponent and few interaction turns, the posterior mostly
   reflects the prior. "Aggressive trapper" is not specified at all.
2. **Robust LP mixture (CDX2 3).** The objective is linear in `(p, v)`, so
   the optimum is a vertex; it is mixed only in true guessing positions.
   CDX2 does not show these occur in Pommerman, adds scipy's `linprog` (or a
   hand LP) per turn, and maps `rho` to "posterior uncertainty" without a
   formula. The pure-strategy restriction of the same objective is exactly
   `(1 - rho) * Q pi + rho * min_b Q`, which STR and I can both accept
   (2(b)).
3. **Safety spec is internally inconsistent (CDX2 5, item 4).** "Exposed"
   actions (losing the only escape if the opponent bombs at a reachable
   cell next move) are only penalised, while actions with a "forced loss"
   found by exact near-term search are pruned. An opponent that can reach
   that cell and bomb there is a depth-2 forced loss, so the two rules
   overlap and the spec does not say which wins. Since CDX2 already
   searches "two simultaneous plies fully" (CDX2 4), the separate
   one-scenario pessimistic bomb is redundant: the depth-2 joint tree
   enumerates every opponent bomb placed after one move.
4. **The transition cap does not protect the clock.** "12,000 transitions
   or 330 ms" (CDX2 4): at M1's 22 us per `FM.step` transition (about 77 us
   on the i5), 12,000 transitions take about 0.9 s on the i5. If the lean
   simulator slips or is slower than the 10 to 14 us estimate, only the
   clock protects the move. The absolute stop at 400 ms leaves 100 ms for
   everything after the stop; M3 measured up to 70 ms (i5 equivalent) of
   such overhead even for the template's trivial loop.
5. **Items are under-weighted for the actual tiebreak.** The tiebreak is our
   own item total across a stage (manual p. 8), not the per-game difference
   CDX2 scores (+0.001 per item of difference, capped). Template games end
   at a median of 113 to 267 steps (TR1 1.2), so items must be front-loaded;
   CDX2 has no opening item race and no item-rate test. TR1's F8 (match
   VerySimpleAgent's ~5 items per 100 steps) should be a gate for every
   proposal.
6. **Beam to 4 plies with predicted opponents** mixes worst-case values at
   ply 2 with model-predicted lines beyond, so `Q[a, b]` no longer has a
   clear meaning (neither a lower bound nor an expectation). Hypersonic's
   beam evidence is from a game without body blocking or kicks (CRIT C11).
7. **Correct points I concede:** the item posterior
   `(20 - revealed) / wood_left` is an approximation because blind pickups
   and double-blast losses are unobserved (CDX2 1, LOC 1.8 cases 20-21);
   draw contempt should stay at 0 until the ranking rule is confirmed
   (CDX2 5); simulator parity must cover kicks and contested cells (CDX2 7).

## 3. Position on each disputed point

### (a) `FM.step` vs a custom lean simulator

- **Concede:** a lean simulator can be made exact. `FM.step` is a perfect
  oracle, and targeted differential fuzzing (synthetic kick, moving-bomb,
  contested-target and chain-through-wood states, not only zoo states,
  which rarely contain kicks) can drive mismatches to zero. The residual
  risk is schedule and coverage of rare cases, not correctness in
  principle. I also concede depth 3 or a wider search needs it.
- **Still reject** making it a prerequisite. M1: full depth 2 runs on
  `FM.step` in 7 ms median on the M4. Depth 2 is where every proposal
  agrees; depth 3 is unproven (STR's own F4).
- **Synthesis:** a hybrid. Trivial transitions (M2: about 89% of depth-2
  transitions) go through a lean fast path of about 40 lines (moves into
  free cells, bomb placement, tick, chains, flames); every other transition
  calls `FM.step`. Fuzzing then has to certify only the fast path plus the
  dispatch predicate, and the hard fixed-point and kick code is never
  reimplemented. Expected speed-up about 3x (0.9 x ~5 us + 0.1 x 22 us,
  UNVERIFIED). Build it only when an experiment shows the extra depth pays.

### (b) Root decision rule

- **Concede:** pure min over opponent replies is too pessimistic as a
  value. Adopt `V(a) = (1 - beta) * min_b Q(a, b) + beta * mean_b Q(a, b)`,
  `beta` in {0, 0.1, 0.3} tuned (Görög's rule normalised, GOR 1.3), with
  the opponent's outcome averaged as before.
- **Still reject** sampling and the LP. Deterministic play is supported by
  every direct comparison (CRIT C5), student opponents do not adapt, and
  sampling adds variance in a one-game format. Cheap way to settle it
  without shipping it: log, on recorded root matrices, how often the LP's
  robust optimum is mixed and how much it beats the best pure action. If
  that gain exceeds 0.01 (win units) on more than 5% of contact turns,
  test the LP; otherwise drop it.
- The hard safety filter stays worst case and outside this rule in all
  three designs; that is agreed.

### (c) Opponent modelling

- **Reject** CDX2's five-type posterior (2.1).
- **Accept as a gated late experiment** STR's one-parameter version
  (softmax over the opponent's 1-ply values, `tau` fitted online), only in
  the `beta` term and only if `beta` itself survives tuning. Its effect is
  bounded by `beta`, so expect it to be within noise; drop `sigma` (1.3).
  Default: uniform mean.

### (d) Search beyond one ply

- **Agreed by all three:** joint depth 2 in contact. M1 makes it cheap.
- **Concede:** the per-root-action anytime order plus a cost prediction
  before starting a layer (STR 1.9) is better than my plain per-action
  loop, and Sequential Halving is a cheap way to pick which root moves get
  a third own ply, if a third ply is ever added.
- **Reject as default:** CDX2's 4-ply beam with predicted opponents (2.6)
  and STR's Layer C before F4 shows depth-2 beats depth-1 at equal time.
  Far from the opponent, all three proposals converge on own-move planning
  with distance-discounted targets; my time-indexed BFS planner and STR's
  potential field are the same thing.

### (e) Loss weight and draw handling

- **Concede:** `lambda` is below 1 under a plausible field (M4: trading
  one extra loss per extra win raises P(1st) from 0.583 to 0.664). My TR1
  claim that every loss is a swing to a direct rival is wrong for weak
  opponents, who are most of a group. Start `lambda = 0.6`, tune it by
  simulated group placement.
- **Still hold:** losses from bugs (timeouts, crashes, filter errors) are
  not a trade and must be zero; the "S_self > 0 for every reply" floor is a
  model-confidence rule, not a risk preference, so `lambda` acts through
  the margin `theta`, the pessimism `k`, `beta` and the attack weights, not
  by removing the floor. Draw = 0, no contempt (agreed with CDX2).
  Double death scores between draw and loss (STR's -25 on a 100 scale).
- The M4 field model is an assumption; refit it with measured per-pairing
  rates from our zoo once the agent exists.

### (f) Deadline

Search stop 250 ms, absolute stop 300 ms, measured from `act` entry. Reasons:
the i5 factor is unmeasured (CRIT finding 5), the harness overhead is
unknown (CRIT 1.3), and M3 shows that even a trivial anytime loop overshoots
its check by up to 70 ms i5-equivalent in the tail. With M1 the normal
operating point is under 100 ms on the i5, so a lower stop costs nothing.
STR's 300/380 is acceptable; CDX2's 330/400 is too tight.

### (g) Offline tuning

- **Concede:** a logistic local-outcome regression (own death and
  opponent death within 15 steps) is a cheap initialiser for the
  evaluation weights (STR L1, CDX2 6.1).
- Then CMA-ES (or SPSA) on at most 8 to 10 parameters, paired seeds,
  both seats, budgets in leaf counts; fitness `W - lambda * L + 0.01 *
  items` per game; final choice among the top candidates by bootstrapped
  P(1st in group) with refitted pairing rates.
- **Reject for now:** TreeStrap (1.6) and any network.

## 4. Revised design: changes vs TR1 only

1. Transitions: `FM.step` for all joint plies (unchanged); hybrid lean fast
   path only after a gated experiment shows extra depth pays (3a).
2. Value backup: `(1 - beta) * min + beta * mean` over opponent replies,
   `beta` tuned in {0, 0.1, 0.3}; deterministic argmax; Stop last in ties.
3. Utility: win +1, loss `-lambda` with `lambda = 0.6` initial, draw 0,
   double death -0.25; items `+0.01` each in tuning fitness.
4. Safety: floor `min_b S_self > 0` unchanged; margin `theta` and `k` become
   tuned parameters, `theta` may ramp down late (STR's `S_th` idea, floor
   untouched); final fallback rung "take them with me" when our death is
   certain under every action.
5. Item posterior keeps a count of unexplained pickups and losses (CDX2).
6. Deadline: search stop 250 ms, absolute 300 ms, cost prediction before
   depth 2 (STR 1.9).
7. Tuning: logistic initialisation, then CMA-ES on <= 10 parameters,
   group-placement selection.
8. New gates: fallback-rung frequency in contact <= 5% (1.5); kill-signal
   precision >= 0.5 (1.4); item rate F8 for all variants.

## 5. The experiment that best resolves the biggest remaining disagreement

The remaining disagreement that matters most is **risk appetite at the
root**: pure max-min (TR1), `(1 - beta) * min + beta * E_q` (STR), or a
robust LP mixture with `rho` (CDX2), together with `lambda`.

Experiment: on the shared core all three accept (tracker, `FM.step` joint
depth 1, depth 2 in contact, agent-free timeline, hard safety floor,
planner), run five root rules: `beta = 0`, `beta = 0.1`, `beta = 0.3`
(uniform mean), CDX2's LP at `rho = 0.35` sampled, and the same LP played
deterministically (argmax of `p`). Each vs VerySimpleAgent, SimpleAgent,
template MCTS at 0.13 s, the DQN template, a held-out random-legal bomber,
and each other; 1,000 paired games per pairing, both seats. Report per
pairing W/L/D, own deaths by cause, items, and the LP-mixing frequency; then
feed the pairing rates into the group Monte Carlo (M4 method, field refit
from the measured rates) for P(1st) and P(top 2).

Decision rule: adopt the rule with the highest P(1st); adopt the LP only if
it beats the best pure rule by >= 3 points of P(1st) and the sampled version
beats its deterministic twin (otherwise mixing adds nothing). The same run
yields `lambda` by refitting the trade-off in M4 with real rates.

## Sources

Local: `FW/forward_model.py` (step phases 133-495), `FW/characters.py:9-60,
107-180`, `FW/agents/base_agent.py`, `SA/heuristic_agent/heuristic_agent/heuristic_agent.py:29-32`,
`SA/very_simple_agent/very_simple_agent/very_simple_agent.py:79`,
`AI_challenge_Manual.pdf` p. 7-8; reports CRIT (finding 5, 1.3, C5, C11),
LOC (1.3, 1.8, 3, 5.2), GOR 1.3, DOCK 3.4, ARX 5.4; Osogami text
`scratchpad/research/arxiv-sweep/txt2/osogami_1902.10870.txt:526-538, 593-600`.
New: `scratchpad/tournament/bench_tree.py` (M1, M2), `overrun.py` (M3),
`group_mc.py` (M4), `field.py` (TR1 1.2).

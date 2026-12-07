# Council round 2: cross-critique (Claude, strength lens)

Date: 2026-12-05. Read in full: `council/claude-tournament-r1.md` (TOUR),
`council/codex-r2.md` (CODEX2), and my `council/claude-strength-r1.md` (R1).
New measurements, M4 Pro, conda env `pommerman_student`, scripts in
`/private/tmp/claude-501/s/701272290349/scratchpad/strength/` (scratch, not
durable):

| Script | What it measures | Result |
|---|---|---|
| `depth2_fm.py` | Full joint depth-2 tree (36 + 36x36 transitions) with framework `ForwardModel.step` plus lean copy, on 40 close-quarters states (Manhattan distance <= 4) from 30 SimpleAgent games | median 18.8 ms, max 42.3 ms per tree; 15.4 us per transition; i5 at 3.4x: median 64 ms, max 144 ms (transitions only). Distinct bomb sets at depth-2 leaves: median 30, max 60 |
| `surv_bench.py` | dypm-style survivability on 13x13 int bitboards (opponent spread k = 3, 12 forward ticks, backward prune, popcount) | 8.2 us per call on M4, about 28 us on the i5 |
| `lambda_group.py` | 5-agent single-game round robin, Monte Carlo (400k groups per point), ties on points broken at random as an item-tiebreak proxy; marginal effect on P(advance) of moving 5 points of our draw rate into wins vs into losses | lambda* = (loss effect) / (win effect) between 0.08 and 0.38 over 12 settings (our W/L 0.2/0.02 to 0.5/0.05, field W/L per game 0.3/0.3 or 0.45/0.45, top 1 or top 2 advance) |

Combined, a full unpruned depth-2 tree with two survivability calls per leaf
costs about 64 to 144 ms (transitions) plus about 72 ms (1,296 x 2 x 28 us)
on the i5: median about 140 ms, worst about 220 ms, before pruning of
duplicate moves into walls. All i5 numbers use the critic's 3.4x factor and
remain UNVERIFIED.

## 1. Critique

### 1.1 Tournament proposal (TOUR)

1. **The kill certificate is optimistic (an error).** TOUR 2.4 computes
   `S_X` with the other agent as "a pessimistic body blocker" that "can occupy
   any cell it reaches within `k` steps" (TOUR lines 185-188). For `S_opp`
   the blocker is us, so this assumes we are in every cell we can reach at
   once. TOUR 2.5 then treats `S_opp = 0` as a forced kill "played
   immediately" (lines 228-232). A position where the opponent escapes
   unless we block two corridors at the same time passes the test. The
   certificate must use no body blocking by us (or only our committed
   cell). R1 1.3 had the same flaw with `k_opp = 2`; I correct it in
   section 3.
2. **The depth-2 time estimate is optimistic but the design survives.**
   TOUR 2.9 estimates 40 to 120 ms on the i5 for depth 2 in contact. My
   measurement gives 64 ms median and 144 ms worst for the transitions
   alone, plus about 70 ms for survivability. With hakozaki's contact-time
   score instead of a plain count, leaves cost more. Their own gate F5
   (M4 max <= 70 ms) is borderline at full width (42 ms + 21 ms + timelines).
   It needs move deduplication and per-root-action anytime cutoffs, which
   TOUR already specifies.
3. **"Opponent outcome = average over its legal replies"** (TOUR 2.5)
   includes the opponent's suicidal replies, so actions that only threaten
   an opponent stepping into flames earn attack credit. Against the
   template field that is harmless. Against safe opponents it biases toward
   empty threats. Average over the opponent's non-suicidal replies.
4. **Phase-independent safety is the wrong lexicographic order for the
   tournament they describe.** TOUR section 3 argues a loss is "a swing of
   one point to a direct rival". In a round robin it is not a swing: our
   loss gives one point to one of four rivals and leaves ours unchanged.
   `lambda_group.py` puts the break-even at lambda* = 0.08 to 0.38: one
   extra win is worth 3 to 12 extra losses for P(advance), under
   independence and random item ties. The statue data (TOUR 1.2) still
   argues for zero *self-inflicted* deaths early, because weak opponents'
   free suicides arrive in the first 113 to 410 steps (median game lengths,
   TOUR 1.2). That supports safety that relaxes with the step count, not
   safety fixed for 801 steps.
5. **F9 (win >= 30 % vs our own attack-off variant, loss <= 5 %) is unlikely
   to pass with fixed tiers.** A mirror with the same filter and depth-2
   tree only dies to setups three or more plies deep, which neither agent
   searches. If F9 fails, TOUR's only remaining tools are attack weights,
   which cannot buy a position its own tiers forbid.
6. **n = 24 for template MCTS vs statue** (13 kills). The direction is
   clear; the rate is not (95 % interval about 33 % to 73 %).

Correct and adopted from TOUR: the field measurement, the items-front-loaded
argument, interval opponent stats with upper bounds for safety, the
relaxation ladder as the fallback, per-root-action anytime depth 2, the
guard returning the precomputed fallback on exceptions.

### 1.2 Codex round 2 (CODEX2)

1. **The 5-type opponent posterior is not computable as specified.**
   One type is "template-MCTS-like mover" (CODEX2 section 3). Predicting
   that type's action requires running the template's MCTS, whose shipped
   loop runs 450 ms (`heuristic_agent.py:29-32`). Even at 130 ms (TOUR
   1.2) it consumes half the turn. "Aggressive trapper" is undefined. The
   likelihood rule "0.80 for its selected action" assumes deterministic
   types, but SimpleAgent draws random directions (LOC 3, items 3 and 7),
   so its "selected action" must be a distribution, again costing several
   policy calls per turn.
2. **Soft safety plus a 65 % model weight is the riskiest combination on the
   table.** CODEX2 5 hard-prunes only when "survival impossible" or a
   "forced loss" is found; an action that loses its only escape under an
   opponent bomb is merely "exposed" and priced into the root value, which
   weights the model expectation `1 - rho = 0.65`. If the model says the
   opponent rarely bombs, the agent walks into exactly the trap template
   MCTS uses to kill a statue 13 times in 24 (TOUR 1.2).
3. **Sampling from the LP mixture.** Same objection as round 1 (CRIT C5);
   CODEX2 adds no evidence for mixing. Note that evaluated over pure
   strategies, CODEX2's objective `(1-rho) * E_pi + rho * min` is exactly my
   R1 backup with `beta = 1 - rho`. The real disagreement is the size of the
   model weight (0.65 vs 0.1) and sampling, not the form.
4. **Beam to four plies with "two most likely plus the most dangerous"
   opponent replies** (CODEX2 4) has no specified backup at mixed
   min/expectation nodes, and spends a 12,000-transition budget on a custom
   simulator that does not exist yet. My measurement shows the full depth-2
   joint tree already costs about 1,300 transitions; a beam beyond it fits
   only with the faster custom simulator, i.e. only after its fidelity gate.
5. **Deadline 330 ms, absolute 400 ms** leaves 100 ms for harness overhead on
   an unmeasured CPU and unknown process model (CRIT 1.3).
6. **Correct and adopted:** the item posterior `(20 - revealed) / wood_left`
   is approximate because of blind pickups and items destroyed while hidden
   (CODEX2 section 1, `forward_model.py:148`); terminals as point
   differential with a small item term; clamping shaping well below terminal
   values.

## 2. Positions on the disputed points

**(a) Framework `ForwardModel.step` vs custom lean simulator. CONCEDE.**
R1 section 2 item 5 claimed the framework step allows only about 370
leaves. That assumed a 10-step framework rollout per leaf. With the
agent-free timeline written by us and cached per bomb set (at most 60
distinct sets per depth-2 tree, measured), the framework handles the full
depth-2 joint tree in 19 ms median on the M4. Depth 3 is out of reach for
either simulator (36x more transitions: about 0.7 s on the M4 with the
framework, about 0.4 s with an 8 us custom step). So the custom step buys
nothing on the critical path. I keep only: own agent-free timeline, own
bitboard reachability, framework step for every transition with agents.
The custom full-rules simulator becomes an offline tool only if tuning
throughput demands it.

**(b) Root rule. PARTLY CONCEDE.** Keep deterministic argmax (all three
agree on no randomness except CODEX2). I concede that my `beta = 0.1` was an
unsupported point value: TOUR's rule (min for our safety, average for their
outcome) and CODEX2's `rho = 0.35` are all instances of
`(1 - beta) * min + beta * E` applied to different quantities. Final form:
our survivability always worst case and hard-filtered; the opponent's
outcome averaged over its non-suicidal replies (TOUR, Osogami); `beta` on the
combined value swept in {0.1, 0.35, 0.65}. I still reject LP mixing and
sampling.

**(c) Opponent modelling. CONCEDE to "none" as the default.** TOUR is
right that one game gives little data, and my `(tau, sigma)` fit had no
Pommerman evidence. It moves to an optional late stage, used only in the
`beta` term and gated by R1 F7. I reject CODEX2's five types (1.2 item 1).

**(d) Search beyond one ply. CONCEDE depth 2 in contact as the core;
reject the beam.** Per-root-action anytime depth 2 (TOUR) is what my
"iterative deepening plus Sequential Halving" reduces to once depth 3 is
infeasible. R1's Layer C (third own ply for the two best root moves) becomes
a gated experiment, not a stage. CODEX2's beam is rejected for the engaged
phase (1.2 item 4); for the far phase TOUR's time-indexed goal planner over
own moves covers 11x11 at negligible cost.

**(e) Loss weight and draws. REJECT "never lose first" as a fixed rule;
CONCEDE early-game safety.** Measured lambda* = 0.08 to 0.38 (section 0).
A draw-to-win conversion is worth several draw-to-loss conversions in a
round robin. But self-kills against suicidal templates forfeit free wins
and end item collection, and those games are over by step 113 to 410
(TOUR 1.2). Position: safety tiers fixed until step 300; from there the
own-survivability threshold relaxes linearly to its floor at step 650, and
`lambda` in the search value is tuned by tournament-format fitness rather
than fixed at 1 (CODEX2) or effectively above 1 (TOUR). Draw contempt stays
0, as CODEX2 says: relaxing the threshold already prices the trade.
Caveats: the simulation assumes independent games and random item
ties, and a knockout or two-game final changes lambda*; the tutors'
ranking rules (CODEX2 8.2) decide.

**(f) Deadline. CONCEDE 250 ms hard internal deadline** (TOUR), with the
normal operating point below it: depth 1 under 10 ms, depth 2 about 140 ms
median on the i5 (EST). My 300/380 ms and CODEX2's 330/400 ms buy at most a
third more leaves, less than one ply, against an unknown harness overhead.

**(g) Offline tuning. CONVERGE.** Objective: TOUR's tournament-format
fitness (bootstrap groups from per-pairing W/D/L), which also settles
`lambda`. Method: logistic local-outcome fit for evaluation weights (all three
proposals have a version of it), then CMA-ES on about 8 to 10 parameters. I
drop TreeStrap to optional: its teacher (depth-3 joint) is affordable
offline (about 1 to 2 s per position on the M4), but nothing shows the
linear leaf is the bottleneck, and fitting to a pessimistic teacher may
import its drawishness.

## 3. Revised design (changes vs R1 only)

1. Simulator: framework `ForwardModel.step` with lean copies for all
   agent transitions (state built per TOUR 2.3); own code only for the
   cached agent-free timeline and bitboard reachability. No custom
   full-rules step on the critical path.
2. Kill certificate: `S_opp` computed with no body blocking by us; kick
   escapes checked as in R1. Body-blocking spread stays in `S_self` (`k_self`
   init 3) and, as a separate soft feature, in the attack term.
3. Search: depth 1 always; depth 2 joint in contact, per root action,
   anytime; Layer C and Sequential Halving removed (gated experiment only).
4. Root: deterministic; worst-case safety tiers (TOUR 2.4 ladder) as hard
   filter; value `(1 - beta) * min + beta * mean over non-suicidal replies`,
   `beta` tuned in {0.1, 0.35, 0.65}.
5. Opponent model: none by default; `(tau, sigma)` is a late optional stage.
6. Anti-draw: R1 terms kept; safety threshold fixed until step 300, then
   relaxes to its floor by step 650; `lambda` tuned by group fitness.
7. Time: 250 ms hard deadline.
8. Tuning: logistic local-outcome fit, then CMA-ES with tournament-format
   fitness; TreeStrap optional.

## 4. The experiment that best resolves the biggest remaining disagreement

The largest open disagreement is how much safety to trade for wins
(TOUR: never; CODEX2: soft safety with a heavy model weight; me: relax late).
**Experiment:** on the shared depth-1 plus depth-2 agent, play three
variants: fixed tiers (TOUR), late relaxation (this document), and soft
safety with `beta = 0.65` (CODEX2-like, deterministic). Each plays 600 paired
games (both seats) against two pools: the template field (VerySimpleAgent,
SimpleAgent, template MCTS at 0.13 s, template DQN) and a safe pool (the
fixed-tier variant itself with attack off, a Python Görög-port). Feed the
per-pairing W/D/L into the 5-agent group simulator for three field mixes
(all template, 3 template + 1 safe, 2 + 2).
**Decision rule:** the variant with the highest P(1st) in the mixed fields
wins, provided it does not lose more than 3 points of P(1st) in the
all-template field. If late relaxation does not beat fixed tiers by at least
3 points of P(1st) in the 2 + 2 field, I concede TOUR's fixed tiers.

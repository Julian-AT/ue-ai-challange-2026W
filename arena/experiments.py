"""Every agent and every experiment behind a design decision.

The exporter (`arena.export`) turns this registry plus the result files into
the web UI's data and the paper's numbers. A finding states what the
numbers mean and why the decision followed; the numbers themselves always
come from the result files.
"""

import json
from dataclasses import dataclass

T2_FAV = (
    'snap:s6@{"beta": 0.1389, "theta": 42, "k_defend": 3, "trap_weight": 0.0416, '
    '"kill_value": 0.3495, "forced_kill_value": 0.5207, "approach_value": 0.2915, '
    '"goal_scale": 0.0187, "hunt_start": 521, "hunt_trap_boost": 3.9972, "k_attack": 1, '
    '"bomb_spot_discount": 0.2481, "gamma": 0.824}'
)
T2_G10 = (
    'snap:s6@{"beta": 0.3026, "theta": 42, "k_defend": 3, "trap_weight": 0.0005, '
    '"kill_value": 0.112, "forced_kill_value": 0.5241, "approach_value": 0.4825, '
    '"goal_scale": 0.0137, "hunt_start": 512, "hunt_trap_boost": 3.2747, "k_attack": 1, '
    '"bomb_spot_discount": 0.2071, "gamma": 0.8015}'
)
T3_MEAN = (
    'snap:x8@{"beta": 0.698, "theta": 35, "k_defend": 2, "trap_weight": 0.086, '
    '"kill_value": 0.3903, "forced_kill_value": 0.1186, "approach_value": 0.2721, '
    '"goal_scale": 0.0149, "hunt_start": 230, "hunt_trap_boost": 3.9986, "k_attack": 1, '
    '"bomb_spot_discount": 0.2297, "gamma": 0.8449}'
)


def _x7(**overrides: object) -> str:
    """The experimental base (S7 plus switches, defaults identical) with overrides."""
    return "snap:x7@" + json.dumps(overrides)


@dataclass(frozen=True)
class Agent:
    spec: str
    name: str
    kind: str
    summary: str


AGENTS = (
    Agent("statue", "Statue", "baseline", "Never moves. Wins only when the opponent kills itself."),
    Agent("random", "Random", "baseline", "Uniformly random actions."),
    Agent(
        "vsa",
        "Very simple agent",
        "course",
        "Course example: a few hand-written rules around bombs and items.",
    ),
    Agent(
        "simple",
        "SimpleAgent",
        "course",
        "The framework's rule agent: Dijkstra to items and enemies, bomb-danger avoidance.",
    ),
    Agent(
        "mcts",
        "Course MCTS",
        "course",
        "Course heuristic agent: Monte Carlo tree search on the framework's forward model, "
        "with the move budget scaled to the tournament CPU.",
    ),
    Agent(
        "dqn",
        "Course DQN",
        "course",
        "Course learning agent: a small convolutional Q-network. The shipped weights "
        "barely move, so most of its games end in draws.",
    ),
    Agent(
        "frankfurt",
        "Frankfurt (Görög)",
        "external",
        "Winner of the NeurIPS 2019 Pommerman competition (C++, depth-limited joint search). "
        "Runs single-threaded here and is adapted from team play, so it is weaker than in the "
        "competition.",
    ),
    Agent(
        "eisenach",
        "Eisenach (Görög)",
        "external",
        "Second at the NeurIPS 2018 Pommerman team competition (C++, tree search to about "
        "depth 2, 100 ms clock). Built from the source of its 2018 image; adapted from team play.",
    ),
    Agent(
        "hakozaki",
        "Hakozaki (IBM)",
        "external",
        "Winner of the NeurIPS 2018 Pommerman team competition (Java, tree search with "
        "pessimistic scenarios). Runs the 2018 image under x86 emulation, so it plays without "
        "the move limit; adapted from team play.",
    ),
    Agent(
        "jasek",
        "Jasek",
        "external",
        "Second at the NeurIPS 2019 Pommerman team radio competition (IMPALA reinforcement "
        "learning with population-based training). Runs the author's weights under x86 "
        "emulation, well within the move limit; adapted from team play.",
    ),
    Agent("snap:s1", "G187 S1", "ours", "Safe item farmer: survivability tiers, no attack."),
    Agent("snap:s3", "G187 S3", "ours", "Adds the joint 6x6 matrix and the depth-2 search."),
    Agent("snap:s4", "G187 S4", "ours", "Adds the hunt schedule and deadlock breaking."),
    Agent("snap:s5", "G187 S5", "ours", "Exact lean simulator, paranoid search to depth 4."),
    Agent("snap:s6", "G187 S6", "ours", "Time guard for deeper iterations; tuned items weight."),
    Agent("snap:s7", "G187 S7", "ours", "S6 with the CMA-ES weights."),
    Agent(
        "snap:s8",
        "G187 S8",
        "ours",
        "S7 that bombs wood for items more eagerly while the opponent is far (B4, B8). "
        "Round 1 submission.",
    ),
)


@dataclass(frozen=True)
class Variant:
    label: str
    spec: str
    time_scale: float | None = None


DECISIONS = ("adopted", "rejected", "reference")


@dataclass(frozen=True)
class Experiment:
    id: str
    title: str
    question: str
    variants: tuple[Variant, ...]
    opponents: tuple[str, ...]
    files: tuple[str, ...]
    decision: str
    finding: str
    time_scale: float | None = 3.4
    pairs: tuple[tuple[str, int], ...] = ()
    seed_base: int = 0


EXPERIMENTS = (
    Experiment(
        id="s0-baselines",
        title="How strong are the course agents?",
        question="Against an agent that never moves, how often do the course agents kill "
        "themselves?",
        variants=(
            Variant("Very simple agent", "vsa"),
            Variant("SimpleAgent", "simple"),
            Variant("Course MCTS", "mcts"),
            Variant("Course DQN", "dqn"),
        ),
        opponents=("statue",),
        files=("s0_field.jsonl", "s0_mcts.jsonl", "s0_dqn.jsonl"),
        decision="reference",
        finding="The course agents lose most of their deaths to their own bombs. A safe agent "
        "that never dies already beats them often, so safety comes first in our design.",
        time_scale=None,
    ),
    Experiment(
        id="s1-farmer",
        title="Safety tiers alone (S1)",
        question="Does a farmer that only avoids death, using survivability over a bomb "
        "timeline, stay alive against every course agent?",
        variants=(Variant("S1", "snap:s1"),),
        opponents=("statue", "random", "vsa", "simple", "dqn", "mcts"),
        files=("s1_gate.jsonl",),
        decision="adopted",
        finding="S1 almost never dies, but it wins only when opponents blow themselves up. "
        "Safety is solved; attacking is the next step.",
    ),
    Experiment(
        id="s3-layer-b",
        title="Depth-2 joint search (S3)",
        question="Does a depth-2 joint search with a kill certificate add wins and avoid "
        "deaths compared with the one-step matrix alone?",
        variants=(
            Variant("S3 with depth 2", "snap:s3"),
            Variant("S3, depth 2 off", 'snap:s3@{"contact_dist": -1}'),
        ),
        opponents=("simple", "snap:s1"),
        files=("s3_exp.jsonl",),
        decision="adopted",
        finding="With depth 2 the agent kills SimpleAgent more often and dies in fewer "
        "double-death trades, so depth 2 runs whenever the opponent is within five cells. "
        "Against the careful S1 it changes little: nearly every game is a draw.",
    ),
    Experiment(
        id="s4-anti-draw",
        title="Hunt schedule and deadlock breaking (S4)",
        question="Do approach goals late in the game and bounce detection turn draws into wins "
        "without new losses?",
        variants=(Variant("S4", "snap:s4"),),
        opponents=("simple", "mcts", "vsa", "snap:s1", "snap:s3"),
        files=("s4_suite.jsonl",),
        decision="adopted",
        finding="Wins against our own earlier versions went up, but so did losses against S3: "
        "replays showed the depth-2 search missing traps that closed three to four moves "
        "later.",
    ),
    Experiment(
        id="s5-depth4",
        title="Exact lean simulator and depth 4 (S5)",
        question="Does a faster exact simulator, used for iterative deepening to depth 4, fix "
        "the late traps?",
        variants=(Variant("S5", "snap:s5"),),
        opponents=("simple", "mcts", "vsa", "snap:s3", "snap:s4"),
        files=("s5_suite.jsonl",),
        decision="adopted",
        finding="The lean simulator is 4.5x faster than the framework's forward model and "
        "identical on more than 100,000 fuzzed transitions. The time saved buys depth 4, "
        "which removed most of the trap losses.",
    ),
    Experiment(
        id="s6-guard",
        title="Time guard for deeper iterations (S6)",
        question="Does starting a deeper iteration only when it is likely to finish keep every "
        "move under the limit at no cost in strength?",
        variants=(Variant("S6", "snap:s6"),),
        opponents=("simple", "mcts", "vsa", "snap:s3", "snap:s5"),
        files=("s6_suite.jsonl",),
        decision="adopted",
        finding="Same strength as S5 with a safety margin on move time.",
    ),
    Experiment(
        id="t2-tuning",
        title="CMA-ES weight tuning (S7)",
        question="Do the weights found by 13 generations of CMA-ES beat the hand-set weights "
        "on seeds the tuner never saw?",
        variants=(Variant("CMA-ES mean", T2_FAV), Variant("Best of generation 10", T2_G10)),
        opponents=("snap:s6", "snap:s5", "snap:s3", "simple", "vsa", "mcts"),
        files=("confirm/t2_fav.jsonl", "confirm/t2_fav2.jsonl", "confirm/t2_g10.jsonl"),
        decision="adopted",
        finding="The distribution mean beat S6 head to head and lost nothing against the course "
        "agents, so it became S7. The single best candidate collected far more items but lost "
        "to S6: chasing items costs safety.",
    ),
    Experiment(
        id="b1-matrix",
        title="Everyone against everyone",
        question="How do all agents rank when every pair plays the same seeds?",
        variants=tuple(Variant(a.name, a.spec) for a in AGENTS),
        opponents=tuple(a.spec for a in AGENTS),
        files=("b1_matrix.jsonl",),
        decision="reference",
        finding="The leaderboard's ratings come from this round robin.",
    ),
    Experiment(
        id="b2-ablations",
        title="What each component buys",
        question="Switch off one part of the agent at a time: how much head-to-head strength, "
        "safety and items does each part contribute?",
        variants=(
            Variant("Full agent", "snap:x7"),
            Variant("One step only (no joint search)", _x7(contact_dist=-1)),
            Variant("Search depth 2", _x7(max_depth=2)),
            Variant("Search depth 3", _x7(max_depth=3)),
            Variant("No kill certificate", _x7(forced_kill_value=0.0)),
            Variant("No attack pressure", _x7(kill_value=0.0, trap_weight=0.0)),
            Variant("Opponent reach k=0", _x7(k_defend=0)),
            Variant("Opponent reach k=1", _x7(k_defend=1)),
            Variant("Opponent reach k=2", _x7(k_defend=2)),
            Variant("Opponent reach k=4", _x7(k_defend=4)),
            Variant("Worst case only (beta 0)", _x7(beta=0.0)),
            Variant("Half average (beta 0.5)", _x7(beta=0.5)),
            Variant("No hunt schedule", _x7(approach_value=0.0, hunt_trap_boost=1.0)),
            Variant("Opponent stats as observed", _x7(opp_stats="observed")),
            Variant("Opponent stats at worst", _x7(opp_stats="max")),
            Variant("Fixed item prior", _x7(item_prior=20 / 36)),
            Variant("No item goals", _x7(goal_scale=0.0)),
            Variant("No deadlock breaking", _x7(bounce_limit=10_000)),
        ),
        opponents=("snap:s7", "simple", "frankfurt"),
        files=("b2_ablations.jsonl",),
        decision="reference",
        finding="Only the joint search clearly pays: without it wins minus losses per game "
        "drop by about 0.2, mostly against S7 and frankfurt. Search beyond depth 2 adds "
        "nothing measurable, and every other switch stays within noise on the pooled net "
        "result. Item goals are what collect the items (8 to 9 per game, under 1 without "
        "them). Single per-opponent gains, such as beta 0.5 against frankfurt, are what "
        "48 comparisons produce by chance; B8 tunes those parameters on more games.",
        pairs=(("snap:s7", 60), ("simple", 25), ("frankfurt", 25)),
        seed_base=3_000_000,
    ),
    Experiment(
        id="b4-far-farming",
        title="Greedier farming away from the opponent",
        question="Do stronger item weights, used only while the opponent is out of contact "
        "range, add items without costing safety?",
        variants=(
            Variant("S7 weights", "snap:x7"),
            Variant("Goal pull 0.03", _x7(goal_scale_far=0.03)),
            Variant("Goal pull 0.045", _x7(goal_scale_far=0.045)),
            Variant("Bomb spots 0.5", _x7(bomb_spot_discount_far=0.5)),
            Variant("Bomb spots 0.8", _x7(bomb_spot_discount_far=0.8)),
            Variant("Pull 0.03, spots 0.5", _x7(goal_scale_far=0.03, bomb_spot_discount_far=0.5)),
            Variant("Pull 0.045, spots 0.8", _x7(goal_scale_far=0.045, bomb_spot_discount_far=0.8)),
            Variant("Slower discount (gamma 0.9)", _x7(gamma_far=0.9)),
        ),
        opponents=("snap:s7", "simple", "frankfurt"),
        files=("b4_far_farming.jsonl",),
        decision="adopted",
        finding="Every bomb-spot variant collects more items, and none changes the pooled net "
        "result. Bomb spots 0.8 adds about 0.9 items per game against S7 and 2 against "
        "SimpleAgent (10.8 per game), with one parameter. The variants seem to lose ground "
        "against frankfurt only because the shared baseline had a lucky run there (+0.60 net, "
        "+0.30 in B2); judged alone, they score as well as S7 does. It goes into the S8 "
        "candidate, whose gate rechecks frankfurt on fresh seeds. Gamma 0.9 lowers items.",
        pairs=(("snap:s7", 75), ("simple", 25), ("frankfurt", 25)),
        seed_base=3_200_000,
    ),
    Experiment(
        id="b3-cpu-speed",
        title="Robustness to the tournament CPU",
        question="The i5-6400 factor of 3.4 is an estimate. How do strength and move time change "
        "if the real machine is faster or slower?",
        variants=tuple(
            Variant(f"S7 at {f}x slower than M4", "snap:s7", time_scale=f)
            for f in (2.0, 3.4, 5.0, 8.0)
        ),
        opponents=("snap:s6", "simple"),
        files=("b3_cpu_speed.jsonl",),
        decision="reference",
        finding="S7 never ran over the limit, even on a machine 8x slower than the M4 (a 62 ms "
        "limit): its longest move always stayed near half the scaled limit. Strength barely "
        "moves either: SimpleAgent loses every game at every speed, and against S6 the "
        "changes stay within noise. The 3.4x estimate does not need to be exact.",
        time_scale=None,
        pairs=(("snap:s6", 75), ("simple", 25)),
        seed_base=3_100_000,
    ),
    Experiment(
        id="b5-kill-depth",
        title="Deeper forced-kill proof",
        question="S7 proves a forced kill two joint moves ahead. Does proving it three or four "
        "moves ahead win more games within the time limit?",
        variants=(
            Variant("Proof depth 2 (S7)", "snap:x7"),
            Variant("Proof depth 3", _x7(kill_depth=3)),
            Variant("Proof depth 4", _x7(kill_depth=4)),
        ),
        opponents=("snap:s7", "simple", "frankfurt"),
        files=("b5_kill_depth.jsonl",),
        decision="rejected",
        finding="Deeper proofs fit the time limit (longest move 90 ms against 147 ms) but win "
        "nothing measurable: the pooled net result changes by +0.00 at depth 3 and +0.02 at "
        "depth 4, both well within noise. S7 keeps depth 2, the cheaper proof.",
        pairs=(("snap:s7", 75), ("simple", 25), ("frankfurt", 25)),
        seed_base=3_300_000,
    ),
    Experiment(
        id="b6-depth5",
        title="Search depth 5",
        question="The time guard already stops deepening when the next ply would not fit. "
        "Does allowing a fifth ply win more, and does it stay within the move limit?",
        variants=(
            Variant("Depth up to 4 (S7)", "snap:x7"),
            Variant("Depth up to 5", _x7(max_depth=5)),
        ),
        opponents=("snap:s7", "simple", "frankfurt"),
        files=("b6_depth5.jsonl",),
        decision="rejected",
        finding="A fifth ply fits the limit (longest move 82 ms against 147 ms) but wins "
        "nothing measurable: the pooled net result changes by +0.02, well within noise. "
        "It matches B2, where capping the search at depth 2 or 3 cost nothing either. "
        "S7 keeps depth 4.",
        pairs=(("snap:s7", 75), ("simple", 25), ("frankfurt", 25)),
        seed_base=3_400_000,
    ),
    Experiment(
        id="b8-tuning",
        title="Second CMA-ES run and the S8 gate",
        question="Starting from S7 with the B4 farming change, do 8 more generations of CMA-ES "
        "find better weights, and does either candidate beat S7 on held-out seeds?",
        variants=(
            Variant("S7 (control)", "snap:x7"),
            Variant("S7 + bomb spots 0.8", "snap:x8"),
            Variant("CMA-ES mean", T3_MEAN),
        ),
        opponents=("snap:s7", "frankfurt", "simple", "eisenach"),
        files=("confirm/t3_x7.jsonl", "confirm/t3_x8.jsonl", "confirm/t3_mean.jsonl"),
        decision="adopted",
        finding="The tuner's fitness stayed flat over 8 generations while its mean drifted far "
        "from S7, so the drift is noise: on held-out seeds the CMA-ES mean collects fewer items "
        "than S7 and overran the move limit 3 times. S7 with bomb spots 0.8 plays as well as S7 "
        "against every opponent and collects 0.3 to 1.2 more items per game (10.1 against "
        "SimpleAgent), so it became S8. Its 11 own deaths in 100 games against frankfurt, "
        "against 8 for S7, are within noise.",
        pairs=(("snap:s7", 100), ("frankfurt", 50), ("simple", 25), ("eisenach", 25)),
        seed_base=3_500_000,
    ),
    Experiment(
        id="b10-close-combat",
        title="Breaking draws in close combat",
        question="Most games against careful opponents are draws. Does pressing for territory, "
        "bombing wood for items in contact as well, or hunting earlier win more of them than S8?",
        variants=(
            Variant("S8 (control)", "snap:x9"),
            Variant("Territory 0.15", 'snap:x9@{"territory_weight": 0.15}'),
            Variant("Territory 0.5", 'snap:x9@{"territory_weight": 0.5}'),
            Variant("Bomb spots 0.8 in contact", 'snap:x9@{"bomb_spot_discount": 0.8}'),
            Variant("Hunt from step 300", 'snap:x9@{"hunt_start": 300}'),
        ),
        opponents=("frankfurt", "eisenach", "snap:s8", "simple"),
        files=(
            "b10/snap_x9.jsonl",
            "b10/snap_x9___territory_weight___0.15_.jsonl",
            "b10/snap_x9___territory_weight___0.5_.jsonl",
            "b10/snap_x9___bomb_spot_discount___0.8_.jsonl",
            "b10/snap_x9___hunt_start___300_.jsonl",
        ),
        decision="rejected",
        finding="On the same seeds as the control, no variant wins more against frankfurt or "
        "eisenach beyond noise. Territory pressure costs about 2 items per game, and at 0.5 it "
        "nets 0.105 less against eisenach (paired 95% interval -0.20 to -0.01). Bombing for "
        "items in contact and hunting from step 300 instead of 521 change nothing measurable. "
        "The territory term stays in the code, switched off.",
        pairs=(("frankfurt", 100), ("eisenach", 100), ("snap:s8", 50), ("simple", 25)),
        seed_base=3_600_000,
    ),
)

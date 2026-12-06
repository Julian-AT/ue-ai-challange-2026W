"""Every agent and every experiment behind a design decision.

The exporter (`arena.export`) turns this registry plus the result files into
the web UI's data and the paper's numbers. A finding states what the
numbers mean and why the decision followed; the numbers themselves always
come from the result files.
"""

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
    Agent("snap:s1", "G187 S1", "ours", "Safe item farmer: survivability tiers, no attack."),
    Agent("snap:s3", "G187 S3", "ours", "Adds the joint 6x6 matrix and the depth-2 search."),
    Agent("snap:s4", "G187 S4", "ours", "Adds the hunt schedule and deadlock breaking."),
    Agent("snap:s5", "G187 S5", "ours", "Exact lean simulator, paranoid search to depth 4."),
    Agent("snap:s6", "G187 S6", "ours", "Time guard for deeper iterations; tuned items weight."),
    Agent("snap:s7", "G187 S7", "ours", "S6 with the CMA-ES weights. Round 1 submission."),
)


@dataclass(frozen=True)
class Variant:
    label: str
    spec: str


DECISIONS = ("adopted", "rejected", "reference", "running", "planned")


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
)

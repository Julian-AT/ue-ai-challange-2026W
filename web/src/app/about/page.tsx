import type { Metadata } from "next";
import { SectionTitle } from "@/components/site/section";

export const metadata: Metadata = { title: "About · G187 Arena" };

const METHOD = [
  [
    "Games",
    "Pommerman free-for-all with two agents on an 11x11 board, 800 steps at most. Only kills count; a game without a kill is a draw. Each seed is played twice with the agents swapping corners, so board luck cancels out.",
  ],
  [
    "Time limit",
    "The tournament gives 500 ms per move on an Intel i5-6400 and replaces a late move with Stop. We emulate that machine as 3.4 times slower than the development machine (Apple M4 Pro), so search budgets and the limit are divided by 3.4. Experiment B3 checks other factors.",
  ],
  [
    "Ratings",
    "Bradley-Terry strengths fitted by minorization-maximization to all round-robin games, a draw counting half a win for each side, one virtual draw per pairing as a prior, shown on an Elo scale with SimpleAgent at 1000. Intervals come from 200 bootstrap resamples of the games within each pairing.",
  ],
  [
    "Intervals",
    "Win and loss rates carry 95% Wilson intervals; net results (wins minus losses) carry normal-approximation intervals.",
  ],
  [
    "Adoption rule",
    "A new version of our agent replaced the old one only if it beat it head to head on seeds the tuner never saw and lost nothing against the course agents.",
  ],
  [
    "Replays",
    "Every round-robin game is stored as its seed and one action digit per step and player. The environment is deterministic, so this reproduces the game exactly. The live board runs the same Python code in your browser through Pyodide.",
  ],
];

export default function AboutPage() {
  return (
    <div className="max-w-[860px] pt-10">
      <SectionTitle title="About">
        G187 Arena documents the Pommerman agent of group 187 for the JKU AI challenge (winter term
        2026), the opponents it was measured against, and every experiment behind its design.
      </SectionTitle>

      <section className="mb-14 rounded-lg border-2 border-foreground p-6">
        <h2 className="text-[26px]">Built mostly by AI</h2>
        <p className="mt-3 text-[16px] leading-relaxed">
          Most of this project, the agent, the arena, the experiments, this website and the paper,
          was written by AI models. Mythos 5.2 did the planning; Opus 5.5 and GPT 6.2 Astra and Sol
          wrote and reviewed the code and ran the experiments. The group set the goals, chose
          between the options the models proposed, and approved the plans and results. Numbers on
          this site are generated from recorded games, not written by hand.
        </p>
      </section>

      <h2 className="mb-6 text-[26px]">Methodology</h2>
      <dl className="divide-y divide-border border-y border-border">
        {METHOD.map(([term, text]) => (
          <div key={term} className="grid gap-2 py-5 sm:grid-cols-[180px_1fr]">
            <dt className="font-medium">{term}</dt>
            <dd className="text-[15px] leading-relaxed text-foreground/85">{text}</dd>
          </div>
        ))}
      </dl>

      <h2 className="mt-14 mb-4 text-[26px]">Opponents</h2>
      <p className="text-[15px] leading-relaxed">
        The course provides SimpleAgent, a very simple rule agent, a Monte Carlo tree search agent
        and a small DQN. As an external reference we built Görög&apos;s frankfurt agent, winner of
        the NeurIPS 2019 Pommerman competition, from its MIT-licensed C++ source. It only supports
        team games, so it plays our 1v1 games as a team game with both teammates dead, and it runs
        single-threaded; treat it as a strong sparring partner rather than the competition version.
      </p>
    </div>
  );
}

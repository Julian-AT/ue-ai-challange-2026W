import type { Metadata } from "next";
import { PageTitle, SectionHeader } from "@/components/site/section";
import { pageMetadata } from "@/lib/site";

export const metadata: Metadata = pageMetadata(
  "About",
  "How the G187 Arena measures Pommerman agents: seat-swapped seeds, an emulated tournament CPU, Bradley-Terry ratings and the opponents we play.",
  "/about",
);

const METHOD: [string, string][] = [
  [
    "Games",
    "Pommerman free-for-all, two agents on an 11×11 board, at most 800 steps. Only kills count.",
  ],
  ["Seats", "Every seed is played twice with the corners swapped, so board luck cancels out."],
  [
    "Time limit",
    "500 ms per move on an i5-6400; we emulate it as 3.4× slower than the Apple M4 Pro, so the limit here is 147 ms.",
  ],
  [
    "Ratings",
    "Bradley-Terry, fitted by minorization-maximization, draws count half, one virtual draw per pairing, Elo scale with SimpleAgent at 1000, 200 bootstrap resamples for the interval.",
  ],
  ["Intervals", "Wilson for win and loss rates, normal approximation for wins minus losses."],
  [
    "Adoption",
    "A new version replaced the old one only if, on seeds the tuner never saw, it played at least as well as the old one against every opponent and lost nothing against the course agents.",
  ],
  [
    "Submission",
    "G187 S8: S7 with greedier item farming while the opponent is far, which plays as well as S7 and collects more power-ups. Everything tested after it (B10) was rejected.",
  ],
  [
    "Replays",
    "Each game is stored as its start state and one action per step and player; the environment is deterministic. Live games run the same Python in your browser via Pyodide.",
  ],
];

const OPPONENTS: [string, string][] = [
  [
    "Course agents",
    "SimpleAgent, a very simple rule agent, a Monte Carlo tree search agent and a small DQN.",
  ],
  [
    "Past competitions",
    "Four NeurIPS Pommerman entries. All of them only know team games, so they play our 1v1 as a team game with both teammates dead.",
  ],
  [
    "frankfurt",
    "Görög's winner of the NeurIPS 2019 competition, built from its MIT-licensed C++ source; single-threaded.",
  ],
  [
    "eisenach",
    "Görög's second place of the NeurIPS 2018 team competition, built from its C++ source.",
  ],
  [
    "hakozaki",
    "IBM's winner of the NeurIPS 2018 team competition, run from a re-upload of its 2018 image under x86 emulation. Its search takes about 180 ms per move there, so it plays without the move limit.",
  ],
  [
    "jasek",
    "Second in the NeurIPS 2019 team radio competition: reinforcement learning, run from its author's weights under x86 emulation.",
  ],
];

function List({ rows }: { rows: [string, string][] }) {
  return (
    <dl className="border-t">
      {rows.map(([term, text]) => (
        <div key={term} className="grid gap-1 border-b py-4 sm:grid-cols-[180px_1fr] sm:gap-6">
          <dt className="text-sm font-medium">{term}</dt>
          <dd className="text-sm text-neutral-600">{text}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function AboutPage() {
  return (
    <>
      <PageTitle title="About">
        The Pommerman agent of group 187, JKU AI challenge, winter term 2026
      </PageTitle>
      <div className="container grid gap-16 lg:grid-cols-12">
        <div className="flex flex-col gap-16 lg:col-span-7">
          <section>
            <SectionHeader title="Method" color="var(--brand-purple)" />
            <List rows={METHOD} />
          </section>
          <section>
            <SectionHeader title="Opponents" color="var(--brand-orange)" />
            <List rows={OPPONENTS} />
          </section>
        </div>
        <aside className="lg:col-span-4 lg:col-start-9">
          <div className="sticky top-28 rounded-xl bg-neutral-900 p-6 text-white ring-1 ring-white/10 ring-inset">
            <p className="mb-4 font-serif text-3xl">Built mostly by AI</p>
            <p className="text-sm leading-relaxed text-neutral-300">
              The agent, the arena, the experiments, this site and the paper were written mostly by
              AI models: Mythos 5.2 for planning; Opus 5.5 and GPT 6.2 Astra and Sol for code,
              reviews and experiments. The group set the goals, chose between options and approved
              plans and results. Every number here is generated from recorded games.
            </p>
          </div>
        </aside>
      </div>
    </>
  );
}

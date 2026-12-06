import type { Metadata } from "next";
import Link from "next/link";
import { LeaderboardTable } from "@/components/tables/leaderboard-table";
import { agents, rated, slug } from "@/lib/data";
import { num, pct } from "@/lib/format";
import type { AgentRow } from "@/types/data";

export const metadata: Metadata = { title: "Leaderboard · G187 Arena" };

function Highlight({ title, leaders, text }: { title: string; leaders: AgentRow[]; text: string }) {
  return (
    <div className="rounded-md bg-card p-4">
      <span className="inline-block rounded-full bg-pill px-3 py-1 text-[15px]">{title}</span>
      <p className="mt-4 text-[15px] leading-relaxed">
        {leaders.map((a, i) => (
          <span key={a.spec}>
            {i > 0 ? (i === leaders.length - 1 ? " and " : ", ") : null}
            <Link href={`/agents/${slug(a.spec)}`} className="font-medium hover:underline">
              {a.name}
            </Link>
          </span>
        ))}{" "}
        {text}
      </p>
    </div>
  );
}

export default function LeaderboardPage() {
  const field = rated();
  const safest = [...field].sort((a, b) => a.loss - b.loss).slice(0, 2);
  const items = [...field].sort((a, b) => b.items - a.items).slice(0, 2);
  const fastest = [...field]
    .filter((a) => a.kind === "ours")
    .sort((a, b) => a.medianP99MoveMs - b.medianP99MoveMs)
    .slice(0, 2);
  const games = agents.reduce((n, a) => n + a.games, 0) / 2;
  return (
    <>
      <section className="-mx-5 bg-surface px-5 pt-10 pb-12">
        <div className="grid gap-8 lg:grid-cols-[1.3fr_1fr]">
          <h1 className="text-[44px] leading-[1.05]">
            Pommerman leaderboard: our agents, the course agents and an external champion
          </h1>
          <div className="space-y-4 text-[15px] leading-relaxed">
            <p>
              Ranking from a round robin of {Math.round(games).toLocaleString("en")} recorded games.
              Every pair played the same seeds from both corners, at the tournament&apos;s move
              limit emulated for an i5-6400.
            </p>
            <p>
              Ratings are Bradley-Terry strengths on an Elo scale with SimpleAgent fixed at 1000. A
              draw counts half a win for each side. See{" "}
              <Link href="/about" className="underline">
                methodology
              </Link>
              .
            </p>
          </div>
        </div>
        <div className="mt-10 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          <Highlight
            title="Strongest"
            leaders={field.slice(0, 2)}
            text={`have the highest ratings (${num(field[0]?.rating)} and ${num(field[1]?.rating)}).`}
          />
          <Highlight
            title="Safest"
            leaders={safest}
            text={`lose the fewest games (${safest.map((a) => pct(a.loss)).join(" and ")}).`}
          />
          <Highlight
            title="Items"
            leaders={items}
            text={`collect the most power-ups per game (${items.map((a) => num(a.items, 1)).join(" and ")}).`}
          />
          <Highlight
            title="Fastest search"
            leaders={fastest}
            text="are our quickest search agents by p99 move time."
          />
        </div>
      </section>
      <section className="pt-10">
        <LeaderboardTable rows={agents} />
      </section>
    </>
  );
}

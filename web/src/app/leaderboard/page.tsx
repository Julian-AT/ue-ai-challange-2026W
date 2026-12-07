import { ArrowUpRight } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { LeaderboardTable } from "@/components/leaderboard/leaderboard-table";
import { HighlightCard } from "@/components/site/highlight-card";
import { agents, rated } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { pageMetadata } from "@/lib/site";

export const metadata: Metadata = pageMetadata(
  "Leaderboard",
  "Bradley-Terry ratings, win, loss and draw rates, power-ups, move times and memory of 17 Pommerman agents, from course baselines to NeurIPS winners.",
  "/leaderboard",
);

export default function LeaderboardPage() {
  const field = rated();
  const safest = [...field].sort((a, b) => a.loss - b.loss).slice(0, 2);
  const items = [...field].sort((a, b) => b.items - a.items).slice(0, 2);
  const fastest = [...field]
    .filter((a) => a.kind === "ours")
    .sort((a, b) => a.medianP99MoveMs - b.medianP99MoveMs)
    .slice(0, 2);
  const games = Math.round(agents.reduce((n, a) => n + a.games, 0) / 2);
  return (
    <>
      <section className="-mt-24 bg-brand-blue-light pt-24">
        <div className="container pt-12 pb-16">
          <div className="grid gap-8 lg:grid-cols-12">
            <h1 className="text-4xl leading-[1.1] md:text-5xl lg:col-span-6">
              Leaderboard: our agents, the course agents and past competition top finishers
            </h1>
            <div className="flex flex-col gap-4 text-sm lg:col-span-5 lg:col-start-8">
              <p>
                Round robin of {games.toLocaleString("en")} games. Every pair plays the same seeds
                from both corners at the tournament&apos;s move limit.
              </p>
              <p>
                Method:{" "}
                <Link href="/about" className="underline underline-offset-2">
                  About
                </Link>
                .
              </p>
            </div>
          </div>
          <div className="mt-8 flex gap-2">
            <Link
              href="/head-to-head"
              className="inline-flex h-9 items-center gap-2 rounded-md bg-brand-purple px-3 text-sm text-white transition-colors hover:bg-brand-purple/90"
            >
              Head to head <ArrowUpRight className="size-4" />
            </Link>
            <Link
              href="/arena"
              className="inline-flex h-9 items-center gap-2 rounded-md border bg-background px-3 text-sm transition-colors hover:bg-neutral-50"
            >
              Watch a game <ArrowUpRight className="size-4" />
            </Link>
          </div>
          <div className="mt-12 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            <HighlightCard
              title="Arena rating"
              leaders={field.slice(0, 2)}
              text={`have the highest ratings (${num(field[0]?.rating)} and ${num(field[1]?.rating)}).`}
            />
            <HighlightCard
              title="Loss rate"
              leaders={safest}
              text={`lose the fewest games (${safest.map((a) => pct(a.loss)).join(" and ")}).`}
            />
            <HighlightCard
              title="Items"
              leaders={items}
              text={`collect the most power-ups (${items.map((a) => num(a.items, 1)).join(" and ")} per game).`}
            />
            <HighlightCard
              title="Move time"
              leaders={fastest}
              text="are our fastest search agents by p99 move time."
            />
          </div>
        </div>
      </section>
      <section className="container pt-8">
        <LeaderboardTable rows={agents} />
      </section>
    </>
  );
}

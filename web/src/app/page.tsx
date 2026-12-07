import { ArrowUpRight } from "lucide-react";
import Link from "next/link";
import { HomeHighlights } from "@/components/cards/home-highlights";
import { HomeTiles } from "@/components/cards/home-tiles";
import { MetricPanel } from "@/components/cards/metric-panel";
import { RatingVsSpeed } from "@/components/cards/scatter-panel";
import { CardTabs } from "@/components/charts/sliding-tabs";
import { DecisionBadge } from "@/components/site/decision-badge";
import { SectionHeader } from "@/components/site/section";
import { SideNav } from "@/components/site/side-nav";
import { agents, experiments } from "@/lib/data";

const SECTIONS = [
  { id: "strength", label: "Strength", color: "var(--brand-purple)" },
  { id: "safety", label: "Safety", color: "var(--brand-yellow)" },
  { id: "items", label: "Items", color: "var(--brand-green)" },
  { id: "speed", label: "Move time", color: "var(--brand-orange)" },
  { id: "resources", label: "Memory", color: "var(--brand-blue)" },
  { id: "decisions", label: "Decisions", color: "var(--foreground)" },
];

function News() {
  const latest = experiments
    .filter((e) => e.decision === "adopted")
    .slice(-2)
    .reverse();
  return (
    <div className="hidden md:col-span-5 md:col-start-8 md:flex md:flex-col lg:col-span-4 lg:col-start-9 xl:col-span-3 xl:col-start-10">
      {latest.map((e) => (
        <Link
          key={e.id}
          href={`/experiments#${e.id}`}
          className="group mb-5 flex items-start justify-between border-b pb-5 transition-colors last:mb-0 hover:border-foreground"
        >
          <div className="flex-1 pr-4">
            <span className="mb-2 text-xs text-brand-purple-dark uppercase dark:text-brand-purple-light">
              Adopted
            </span>
            <p className="text-base">{e.title}</p>
            <p className="line-clamp-2 text-sm leading-snug text-neutral-400">{e.finding}</p>
          </div>
          <div className="flex size-8 items-center justify-center rounded-lg bg-neutral-50 transition-colors group-hover:bg-brand-purple-dark">
            <ArrowUpRight className="size-4 transition-colors group-hover:text-white" />
          </div>
        </Link>
      ))}
    </div>
  );
}

export default function Home() {
  const hasMemory = agents.some((a) => a.peakRssMb);
  const sections = SECTIONS.filter((s) => s.id !== "resources" || hasMemory);
  return (
    <div className="pb-24">
      <section className="container pt-2 pb-10 md:pb-16">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-12">
          <div className="md:col-span-6">
            <h1 className="mb-4 text-5xl leading-[0.95] md:text-6xl lg:text-[5rem]">
              Pommerman agents, measured
            </h1>
            <p className="max-w-[34ch] md:text-lg">
              Every agent on the same seeds, at the tournament&apos;s time limit
            </p>
          </div>
          <News />
        </div>
      </section>

      <HomeHighlights />
      <HomeTiles />

      <div className="container grid grid-cols-12 gap-x-7">
        <aside className="hidden lg:col-span-2 lg:block">
          <SideNav items={sections} />
        </aside>
        <div className="col-span-full flex flex-col gap-16 lg:col-span-10">
          <section>
            <SectionHeader
              id="strength"
              title="Strength"
              color="var(--brand-purple)"
              description="Round robin of every agent pair, both corners, emulated tournament CPU"
              link={{ href: "/leaderboard", label: "Leaderboard" }}
            />
            <div className="flex flex-col gap-8">
              <CardTabs
                tabs={[
                  {
                    id: "rating",
                    label: "Arena rating",
                    content: <MetricPanel metric="rating" shown={10} />,
                  },
                  { id: "win", label: "Win rate", content: <MetricPanel metric="win" /> },
                ]}
              />
              <CardTabs
                tabs={[
                  { id: "scatter", label: "Rating vs. move time", content: <RatingVsSpeed /> },
                ]}
              />
            </div>
          </section>
          <section>
            <SectionHeader
              id="safety"
              title="Safety"
              color="var(--brand-yellow)"
              description="A loss costs more than a draw"
            />
            <CardTabs
              tabs={[
                { id: "loss", label: "Loss rate", content: <MetricPanel metric="loss" /> },
                { id: "draw", label: "Draw rate", content: <MetricPanel metric="draw" /> },
              ]}
            />
          </section>
          <section>
            <SectionHeader
              id="items"
              title="Items"
              color="var(--brand-green)"
              description="Collected power-ups break ties in the group stage"
            />
            <CardTabs
              tabs={[
                { id: "items", label: "Items per game", content: <MetricPanel metric="items" /> },
              ]}
            />
          </section>
          <section>
            <SectionHeader
              id="speed"
              title="Move time"
              color="var(--brand-orange)"
              description="500 ms per move on an i5-6400, emulated as 147 ms here"
            />
            <CardTabs
              tabs={[
                { id: "p99", label: "p99 move time", content: <MetricPanel metric="p99" /> },
                { id: "worst", label: "Slowest move", content: <MetricPanel metric="worst" /> },
              ]}
            />
          </section>
          {hasMemory ? (
            <section>
              <SectionHeader id="resources" title="Memory" color="var(--brand-blue)" />
              <CardTabs
                tabs={[
                  { id: "rss", label: "Peak memory", content: <MetricPanel metric="memory" /> },
                ]}
              />
            </section>
          ) : null}
          <section>
            <SectionHeader
              id="decisions"
              title="Decisions"
              link={{ href: "/experiments", label: "All experiments" }}
              description="Every change was tested on unseen seeds before it was kept"
            />
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {experiments.map((e) => (
                <Link
                  key={e.id}
                  href={`/experiments#${e.id}`}
                  className="group flex flex-col gap-2 rounded-lg border p-4 transition-colors hover:border-foreground"
                >
                  <DecisionBadge decision={e.decision} />
                  <p className="font-serif text-xl">{e.title}</p>
                  <p className="line-clamp-2 text-sm text-neutral-500">{e.finding}</p>
                </Link>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

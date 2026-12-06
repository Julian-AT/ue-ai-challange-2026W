import { ArrowUpRight } from "lucide-react";
import Link from "next/link";
import { BarChart } from "@/components/charts/bar-chart";
import { Scatter } from "@/components/charts/scatter";
import { ChartCard, SectionTitle } from "@/components/site/section";
import { agentColor } from "@/lib/colors";
import { experiments, rated } from "@/lib/data";
import { pct } from "@/lib/format";

const SECTIONS = [
  { id: "strength", label: "Strength" },
  { id: "safety", label: "Safety" },
  { id: "items", label: "Items" },
  { id: "speed", label: "Move time" },
  { id: "decisions", label: "Decisions" },
];

export default function Home() {
  const field = rated();
  const latest = experiments
    .filter((e) => e.decision === "adopted")
    .slice(-2)
    .reverse();
  const byWin = [...field].sort((a, b) => b.win - a.win);
  const byItems = [...field].sort((a, b) => b.items - a.items);
  const bySpeed = [...field]
    .filter((a) => a.medianP99MoveMs > 0)
    .sort((a, b) => a.medianP99MoveMs - b.medianP99MoveMs);

  return (
    <>
      <section className="grid gap-10 pt-10 pb-16 lg:grid-cols-[1fr_330px]">
        <div>
          <h1 className="text-[56px] leading-[0.95] sm:text-[80px]">
            Pommerman agents,
            <br />
            measured in the open
          </h1>
          <p className="mt-6 max-w-[420px] text-[18px] leading-snug">
            Every agent we built or played against, on the same seeds, at the tournament&apos;s time
            limit. With the experiments behind each design decision.
          </p>
        </div>
        <div className="divide-y divide-border border-b border-border">
          {latest.map((e) => (
            <Link key={e.id} href={`/experiments#${e.id}`} className="group block py-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-[13px] text-brand-plum dark:text-brand">ADOPTED</p>
                  <p className="mt-1 text-[16px] font-medium">{e.title}</p>
                  <p className="mt-1 text-[14px] leading-snug text-muted-foreground">
                    {e.question}
                  </p>
                </div>
                <span className="flex size-8 shrink-0 items-center justify-center rounded-md bg-pill">
                  <ArrowUpRight className="size-4" />
                </span>
              </div>
            </Link>
          ))}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-3">
        <ChartCard
          title="Arena rating"
          subtitle="Bradley-Terry rating on an Elo scale, SimpleAgent = 1000 · Higher is better"
          href="/leaderboard"
        >
          <BarChart
            ariaLabel="Arena rating per agent"
            bars={field.slice(0, 10).map((a) => ({
              key: a.spec,
              label: a.name,
              value: a.rating ?? 0,
              color: agentColor(a.spec),
            }))}
          />
        </ChartCard>
        <ChartCard
          title="Win rate"
          subtitle="Share of all round-robin games won · Higher is better"
          href="/head-to-head"
        >
          <BarChart
            ariaLabel="Win rate per agent"
            max={1}
            format={(v) => `${Math.round(v * 100)}`}
            bars={byWin.slice(0, 10).map((a) => ({
              key: a.spec,
              label: a.name,
              value: a.win,
              color: agentColor(a.spec),
            }))}
          />
        </ChartCard>
        <ChartCard
          title="Move time"
          subtitle="Median of per-game p99 move time (ms, i5 emulation) · Lower is better"
          href="/leaderboard"
        >
          <BarChart
            ariaLabel="Move time per agent"
            format={(v) => v.toFixed(v < 10 ? 1 : 0)}
            bars={bySpeed.slice(0, 10).map((a) => ({
              key: a.spec,
              label: a.name,
              value: a.medianP99MoveMs,
              color: agentColor(a.spec),
            }))}
          />
        </ChartCard>
      </section>

      <div className="mt-24 grid gap-10 lg:grid-cols-[200px_1fr]">
        <aside className="hidden lg:block">
          <nav className="sticky top-32 space-y-3 text-[14px]">
            {SECTIONS.map((s) => (
              <a
                key={s.id}
                href={`#${s.id}`}
                className="flex items-center gap-2.5 text-muted-foreground hover:text-foreground"
              >
                <span aria-hidden className="size-2 bg-current" />
                {s.label}
              </a>
            ))}
          </nav>
        </aside>
        <div className="space-y-24">
          <div>
            <SectionTitle
              id="strength"
              title="Strength"
              link={{ href: "/leaderboard", label: "Full leaderboard" }}
            >
              One round robin: every pair of agents plays the same seeds twice, once from each
              corner. Kills decide games; a game nobody wins in 800 steps is a draw.
            </SectionTitle>
            <div className="space-y-4">
              <ChartCard
                title="Arena rating with 95% interval"
                subtitle="Intervals from 200 bootstrap resamples of the games of each pairing"
              >
                <BarChart
                  minWidth={1100}
                  ariaLabel="Arena rating with intervals"
                  bars={field.map((a) => ({
                    key: a.spec,
                    label: a.name,
                    value: a.rating ?? 0,
                    low: a.ratingCi[0] ?? undefined,
                    high: a.ratingCi[1] ?? undefined,
                    color: agentColor(a.spec),
                  }))}
                />
              </ChartCard>
              <ChartCard
                title="Rating vs. move time"
                subtitle="Median p99 move time per game, log scale · The shaded corner is strong and fast"
              >
                <Scatter
                  xLog
                  xLabel="p99 move time (ms, log scale)"
                  yLabel="Arena rating"
                  format={(v) => `${v}`}
                  quadrant={{ xMax: 147, yMin: 1200 }}
                  points={field
                    .filter((a) => a.medianP99MoveMs > 0)
                    .map((a) => ({
                      key: a.spec,
                      label: a.name,
                      x: a.medianP99MoveMs,
                      y: a.rating ?? 0,
                      color: agentColor(a.spec),
                    }))}
                />
              </ChartCard>
            </div>
          </div>

          <div>
            <SectionTitle id="safety" title="Safety" color="var(--brand-orange)">
              Losing hurts more than drawing. How often does each agent die, by any cause?
            </SectionTitle>
            <ChartCard
              title="Loss rate"
              subtitle="Share of round-robin games lost (killed or self-destructed) · Lower is better"
            >
              <BarChart
                minWidth={1100}
                ariaLabel="Loss rate per agent"
                max={1}
                format={(v) => pct(v, 0)}
                bars={[...field]
                  .sort((a, b) => a.loss - b.loss)
                  .map((a) => ({
                    key: a.spec,
                    label: a.name,
                    value: a.loss,
                    color: agentColor(a.spec),
                  }))}
              />
            </ChartCard>
          </div>

          <div>
            <SectionTitle id="items" title="Items" color="var(--brand-green)">
              Collected power-ups break ties in the tournament ranking.
            </SectionTitle>
            <ChartCard
              title="Items per game"
              subtitle="Mean over all round-robin games · Higher is better"
            >
              <BarChart
                minWidth={1100}
                ariaLabel="Items per game"
                format={(v) => v.toFixed(1)}
                bars={byItems.map((a) => ({
                  key: a.spec,
                  label: a.name,
                  value: a.items,
                  color: agentColor(a.spec),
                }))}
              />
            </ChartCard>
          </div>

          <div>
            <SectionTitle id="speed" title="Move time" color="var(--brand-yellow)">
              The tournament allows 500 ms per move on an i5-6400; a late move becomes Stop. We
              emulate that CPU as 3.4x slower than the development machine.
            </SectionTitle>
            <ChartCard
              title="Worst move"
              subtitle="Slowest single move over all round-robin games (ms, emulated limit 147 ms)"
            >
              <BarChart
                minWidth={1100}
                ariaLabel="Worst move time"
                format={(v) => v.toFixed(0)}
                bars={[...field]
                  .sort((a, b) => a.maxMoveMs - b.maxMoveMs)
                  .map((a) => ({
                    key: a.spec,
                    label: a.name,
                    value: a.maxMoveMs,
                    color: agentColor(a.spec),
                  }))}
              />
            </ChartCard>
          </div>

          <div>
            <SectionTitle
              id="decisions"
              title="Decisions"
              color="var(--brand)"
              link={{ href: "/experiments", label: "All experiments" }}
            >
              Each version of our agent was adopted only after it beat the previous one on seeds it
              had never seen.
            </SectionTitle>
            <div className="grid gap-4 md:grid-cols-2">
              {experiments.slice(1, 7).map((e) => (
                <Link
                  key={e.id}
                  href={`/experiments#${e.id}`}
                  className="rounded-lg border border-border p-5 transition-colors hover:bg-surface"
                >
                  <p className="text-[12px] uppercase tracking-wide text-muted-foreground">
                    {e.decision}
                  </p>
                  <p className="mt-1 font-serif text-[20px]">{e.title}</p>
                  <p className="mt-2 text-[14px] leading-snug text-muted-foreground">{e.finding}</p>
                </Link>
              ))}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

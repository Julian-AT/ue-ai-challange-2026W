import type { Metadata } from "next";
import Link from "next/link";
import { NetBars } from "@/components/charts/net-bars";
import { SectionTitle } from "@/components/site/section";
import { agentName, experiments } from "@/lib/data";
import { pct } from "@/lib/format";
import { netInterval } from "@/lib/stats";
import { cn } from "@/lib/utils";
import type { Experiment, ExperimentRow } from "@/types/data";

export const metadata: Metadata = { title: "Experiments · G187 Arena" };

const BADGE: Record<Experiment["decision"], string> = {
  adopted: "bg-brand-green/15 text-brand-green",
  rejected: "bg-destructive/15 text-destructive",
  reference: "bg-pill text-foreground/75",
  running: "bg-brand-yellow/25 text-foreground",
  planned: "bg-pill text-muted-foreground",
};

function ResultChart({
  title,
  rows,
  label,
}: {
  title: string;
  rows: ExperimentRow[];
  label: (r: ExperimentRow) => string;
}) {
  return (
    <div>
      <h3 className="mb-1 font-sans text-[14px] font-semibold">{title}</h3>
      <p className="mb-3 text-[12.5px] text-muted-foreground">
        Net result = wins minus losses, share of games, with 95% interval · right column: won / lost
        / items per game (games)
      </p>
      <NetBars
        ariaLabel={title}
        format={(v) => `${v > 0 ? "+" : ""}${Math.round(v * 100)}`}
        bars={rows.map((r, i) => {
          const [low, high] = netInterval(r);
          return {
            key: `${r.variant}-${r.opponent}-${r.timeScale}`,
            label: label(r),
            value: r.win - r.loss,
            low,
            high,
            color: i === 0 && rows.length > 1 ? "var(--muted-foreground)" : "var(--brand)",
            note: `${pct(r.win, 0)} / ${pct(r.loss, 0)} / ${r.items.toFixed(1)} (${r.games})`,
          };
        })}
      />
    </div>
  );
}

function ExperimentCard({ e }: { e: Experiment }) {
  const opponents = [...new Set(e.rows.map((r) => r.opponent))];
  const labels = e.variants.map((v) => v.label);
  return (
    <article id={e.id} className="scroll-mt-28 rounded-lg border border-border">
      <header className="border-b border-border bg-surface px-5 py-4">
        <div className="flex flex-wrap items-center gap-3">
          <span
            className={cn(
              "rounded-full px-2.5 py-0.5 text-[12px] font-medium uppercase",
              BADGE[e.decision],
            )}
          >
            {e.decision}
          </span>
          <span className="font-mono text-[12px] text-muted-foreground">{e.id}</span>
        </div>
        <h2 className="mt-2 text-[26px]">{e.title}</h2>
        <p className="mt-1 max-w-[760px] text-[15px] leading-relaxed">{e.question}</p>
      </header>
      <div className="space-y-8 px-5 py-6">
        {e.id === "b1-matrix" ? (
          <p className="text-[15px]">
            Shown as the{" "}
            <Link href="/head-to-head" className="underline">
              head-to-head matrix
            </Link>{" "}
            and the{" "}
            <Link href="/leaderboard" className="underline">
              leaderboard
            </Link>
            .
          </p>
        ) : e.rows.length === 0 ? (
          <p className="text-[15px] text-muted-foreground">No games recorded yet.</p>
        ) : labels.length === 1 ? (
          <ResultChart
            title={`${labels[0]} against each opponent`}
            rows={e.rows}
            label={(r) => agentName(r.opponent)}
          />
        ) : (
          opponents.map((opponent) => (
            <ResultChart
              key={opponent}
              title={`Against ${agentName(opponent)}`}
              rows={labels.flatMap((label) =>
                e.rows.filter((r) => r.variant === label && r.opponent === opponent),
              )}
              label={(r) => r.variant}
            />
          ))
        )}
        {e.finding ? (
          <div className="rounded-md bg-surface p-4">
            <p className="text-[12px] font-semibold uppercase tracking-wide text-muted-foreground">
              Finding
            </p>
            <p className="mt-1 text-[15px] leading-relaxed">{e.finding}</p>
          </div>
        ) : null}
      </div>
    </article>
  );
}

export default function ExperimentsPage() {
  return (
    <div className="pt-10">
      <SectionTitle title="Experiments" color="var(--brand)">
        Every design decision with the games behind it, in the order they were made. Adopted and
        rejected variants both stay here. All games are seat-swapped pairs on seeds not used for
        tuning, at the emulated tournament time limit.
      </SectionTitle>
      <div className="grid gap-10 lg:grid-cols-[220px_1fr]">
        <nav className="hidden lg:block">
          <ol className="sticky top-32 space-y-2.5 text-[13.5px]">
            {experiments.map((e) => (
              <li key={e.id}>
                <a
                  href={`#${e.id}`}
                  className="flex gap-2 text-muted-foreground hover:text-foreground"
                >
                  <span aria-hidden className="mt-1.5 size-2 shrink-0 bg-current" />
                  {e.title}
                </a>
              </li>
            ))}
          </ol>
        </nav>
        <div className="space-y-8">
          {experiments.map((e) => (
            <ExperimentCard key={e.id} e={e} />
          ))}
        </div>
      </div>
    </div>
  );
}

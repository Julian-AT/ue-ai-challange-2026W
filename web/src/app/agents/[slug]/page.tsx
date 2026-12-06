import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { NetBars } from "@/components/charts/net-bars";
import { ChartCard } from "@/components/site/section";
import { agentColor } from "@/lib/colors";
import { agentBySlug, agentName, agents, experiments, matrix, slug } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { netInterval } from "@/lib/stats";

export const dynamicParams = false;

export function generateStaticParams() {
  return agents.map((a) => ({ slug: slug(a.spec) }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug: value } = await params;
  return { title: `${agentBySlug(value)?.name ?? "Agent"} · G187 Arena` };
}

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-lg border border-border p-4">
      <p className="text-[13px] text-muted-foreground">{label}</p>
      <p className="mt-1 font-serif text-[30px] leading-none">{value}</p>
      {sub ? <p className="mt-1.5 text-[12.5px] text-muted-foreground">{sub}</p> : null}
    </div>
  );
}

export default async function AgentPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug: value } = await params;
  const agent = agentBySlug(value);
  if (!agent) notFound();
  const row = matrix.agents.indexOf(agent.spec);
  const results = matrix.agents
    .flatMap((opponent, j) => {
      const s = row >= 0 ? matrix.cells[row][j] : null;
      return s && s.games > 0 ? [{ opponent, s }] : [];
    })
    .sort((a, b) => b.s.win - b.s.loss - (a.s.win - a.s.loss));
  const versions = agents.filter((a) => a.kind === "ours");
  const mentioned = experiments.filter((e) =>
    e.variants.some((v) => v.spec === agent.spec || v.spec.startsWith(`${agent.spec}@`)),
  );
  return (
    <div className="pt-10">
      <div className="flex items-center gap-3">
        <span className="size-5" style={{ background: agentColor(agent.spec) }} />
        <span className="font-mono text-[13px] text-muted-foreground">{agent.spec}</span>
      </div>
      <h1 className="mt-3 text-[52px] leading-none">{agent.name}</h1>
      <p className="mt-4 max-w-[720px] text-[17px] leading-relaxed">{agent.summary}</p>

      <div className="mt-10 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <Stat
          label="Arena rating"
          value={num(agent.rating)}
          sub={
            agent.ratingCi[0] !== null
              ? `95%: ${num(agent.ratingCi[0])} to ${num(agent.ratingCi[1])}`
              : undefined
          }
        />
        <Stat label="Won" value={pct(agent.win)} sub={`of ${agent.games} games`} />
        <Stat label="Lost" value={pct(agent.loss)} />
        <Stat label="Items per game" value={num(agent.items, 2)} />
        <Stat
          label="p99 move time"
          value={`${num(agent.medianP99MoveMs, 1)} ms`}
          sub={`worst ${num(agent.maxMoveMs, 1)} ms`}
        />
      </div>

      <div className="mt-10 grid items-start gap-6 lg:grid-cols-[1fr_300px]">
        <ChartCard
          title="Against each opponent"
          subtitle="Net result (wins minus losses) with 95% interval · won / lost / items (games)"
        >
          {results.length ? (
            <NetBars
              ariaLabel={`${agent.name} against each opponent`}
              format={(v) => `${v > 0 ? "+" : ""}${Math.round(v * 100)}`}
              bars={results.map(({ opponent, s: summary }) => {
                const [low, high] = netInterval(summary);
                return {
                  key: opponent,
                  label: agentName(opponent),
                  value: summary.win - summary.loss,
                  low,
                  high,
                  color: agentColor(opponent),
                  note: `${pct(summary.win, 0)} / ${pct(summary.loss, 0)} / ${summary.items.toFixed(1)} (${summary.games})`,
                };
              })}
            />
          ) : (
            <p className="text-[15px] text-muted-foreground">Not in the round robin yet.</p>
          )}
        </ChartCard>
        <aside className="space-y-6">
          {agent.kind === "ours" ? (
            <div>
              <h2 className="font-sans text-[14px] font-semibold">Versions</h2>
              <ol className="mt-3 space-y-1.5 text-[14px]">
                {versions.map((v) => (
                  <li key={v.spec}>
                    <Link
                      href={`/agents/${slug(v.spec)}`}
                      className={v.spec === agent.spec ? "font-semibold" : "hover:underline"}
                    >
                      {v.name}
                    </Link>
                    <span className="text-muted-foreground"> · {v.summary}</span>
                  </li>
                ))}
              </ol>
            </div>
          ) : null}
          {mentioned.length ? (
            <div>
              <h2 className="font-sans text-[14px] font-semibold">Experiments</h2>
              <ul className="mt-3 space-y-1.5 text-[14px]">
                {mentioned.map((e) => (
                  <li key={e.id}>
                    <Link href={`/experiments#${e.id}`} className="hover:underline">
                      {e.title}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          <Link
            href={`/arena?a=${encodeURIComponent(agent.spec)}`}
            className="inline-flex h-9 items-center rounded-md bg-foreground px-3 text-[14px] font-medium text-background"
          >
            Watch it play
          </Link>
        </aside>
      </div>
    </div>
  );
}

import { ArrowUpRight } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { OpponentPanel } from "@/components/cards/opponent-panel";
import { AgentGlyph } from "@/components/site/agent-glyph";
import { DecisionBadge } from "@/components/site/decision-badge";
import { SectionHeader } from "@/components/site/section";
import { agentColor } from "@/lib/colors";
import { agentBySlug, agentName, agents, experiments, matrix, slug } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { pageMetadata } from "@/lib/site";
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
  const agent = agentBySlug(value);
  const name = agent?.name ?? "Agent";
  return pageMetadata(
    name,
    `${name} in the G187 Pommerman benchmark: rating, results against every opponent, move times and memory.${agent?.summary ? ` ${agent.summary}` : ""}`,
    `/agents/${value}`,
  );
}

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="flex flex-col gap-1 rounded-lg border p-4">
      <p className="text-xs text-neutral-500">{label}</p>
      <p className="font-serif text-3xl leading-none">{value}</p>
      {sub ? <p className="text-xs text-neutral-500">{sub}</p> : null}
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
      const s = row >= 0 ? matrix.cells[row]?.[j] : null;
      if (!s || s.games === 0) return [];
      const [low, high] = netInterval(s);
      return [
        {
          key: opponent,
          label: agentName(opponent),
          color: agentColor(opponent),
          win: s.win,
          loss: s.loss,
          draw: s.draw,
          games: s.games,
          items: s.items,
          low,
          high,
        },
      ];
    })
    .sort((a, b) => b.win - b.loss - (a.win - a.loss));
  const versions = agents.filter((a) => a.kind === "ours");
  const related = experiments.filter((e) =>
    e.variants.some((v) => v.spec === agent.spec || v.spec.startsWith(`${agent.spec}@`)),
  );
  const playable = agent.kind !== "external";
  return (
    <>
      <section className="container pt-9 pb-10">
        <div className="mb-4 flex items-center gap-2 text-sm text-neutral-500">
          <AgentGlyph kind={agent.kind} className="size-4 text-foreground" />
          <span className="font-mono">{agent.spec}</span>
        </div>
        <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-5xl leading-none md:text-6xl">{agent.name}</h1>
            <p className="mt-4 max-w-[60ch] md:text-lg">{agent.summary}</p>
          </div>
          {playable ? (
            <Link
              href={`/arena?a=${encodeURIComponent(agent.spec)}`}
              className="inline-flex h-9 w-fit items-center gap-2 rounded-lg bg-brand-purple-dark px-3 text-sm text-white transition-colors hover:bg-brand-purple-dark/90"
            >
              Watch it play <ArrowUpRight className="size-4" />
            </Link>
          ) : null}
        </div>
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
          <Stat label="Won" value={pct(agent.win)} sub={`${agent.games} games`} />
          <Stat label="Lost" value={pct(agent.loss)} sub={`drawn ${pct(agent.draw)}`} />
          <Stat label="Items per game" value={num(agent.items, 2)} />
          <Stat
            label="p99 move time"
            value={`${num(agent.medianP99MoveMs, 1)} ms`}
            sub={`slowest ${num(agent.maxMoveMs, 1)} ms`}
          />
        </div>
      </section>

      <div className="container grid items-start gap-10 lg:grid-cols-12">
        <div className="lg:col-span-8">
          {results.length ? (
            <div className="rounded-lg border p-4">
              <OpponentPanel name={agent.name} data={results} />
            </div>
          ) : null}
        </div>
        <aside className="flex flex-col gap-10 lg:col-span-4">
          {agent.kind === "ours" ? (
            <div>
              <SectionHeader title="Versions" color="var(--brand-purple)" />
              <ol className="-mt-4 flex flex-col">
                {versions.map((v) => (
                  <li key={v.spec}>
                    <Link
                      href={`/agents/${slug(v.spec)}`}
                      className="group flex items-start justify-between gap-4 border-b py-3 transition-colors hover:border-foreground"
                    >
                      <span>
                        <span className={v.spec === agent.spec ? "font-medium" : ""}>{v.name}</span>
                        <span className="block text-sm text-neutral-500">{v.summary}</span>
                      </span>
                      <span className="text-sm tabular-nums">{num(v.rating)}</span>
                    </Link>
                  </li>
                ))}
              </ol>
            </div>
          ) : null}
          {related.length ? (
            <div>
              <SectionHeader title="Experiments" />
              <ul className="-mt-4 flex flex-col">
                {related.map((e) => (
                  <li key={e.id}>
                    <Link
                      href={`/experiments#${e.id}`}
                      className="flex items-center justify-between gap-4 border-b py-3 transition-colors hover:border-foreground"
                    >
                      {e.title}
                      <DecisionBadge decision={e.decision} />
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </aside>
      </div>
    </>
  );
}

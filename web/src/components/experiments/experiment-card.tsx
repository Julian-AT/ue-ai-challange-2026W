import { ArrowUpRight } from "lucide-react";
import Link from "next/link";
import { NetChart } from "@/components/charts/net-chart";
import { CardTabs } from "@/components/charts/sliding-tabs";
import { DecisionBadge } from "@/components/site/decision-badge";
import { resultGroups } from "@/lib/experiment-view";
import type { Experiment } from "@/types/data";

const LINKED: Record<string, { href: string; label: string }[]> = {
  "b1-matrix": [
    { href: "/leaderboard", label: "Leaderboard" },
    { href: "/head-to-head", label: "Head to head" },
  ],
};

export function ExperimentCard({ e, watch }: { e: Experiment; watch?: string }) {
  const groups = resultGroups(e);
  const links = LINKED[e.id];
  return (
    <article id={e.id} className="scroll-mt-36">
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <DecisionBadge decision={e.decision} />
        <span className="font-mono text-xs text-neutral-500">{e.id}</span>
        {e.date ? <span className="text-xs text-neutral-500">{e.date}</span> : null}
      </div>
      <h2 className="mb-2">{e.title}</h2>
      <p className="mb-6 max-w-[70ch] text-sm text-neutral-600">{e.question}</p>
      {links ? (
        <div className="mb-6 flex gap-2">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className="group inline-flex items-center gap-2 text-sm font-medium"
            >
              {l.label}
              <span className="flex size-8 items-center justify-center bg-foreground text-background transition-colors group-hover:bg-brand-purple">
                <ArrowUpRight className="size-4" />
              </span>
            </Link>
          ))}
        </div>
      ) : (
        <CardTabs
          tabs={groups.map((g) => ({
            id: g.id,
            label: g.label,
            content: (
              <>
                <p className="mb-3 text-xs text-neutral-500">
                  Net result: won minus lost, percentage points, 95% interval
                </p>
                <NetChart data={g.bars} />
              </>
            ),
          }))}
        />
      )}
      <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <p className="max-w-[70ch] border-l-2 border-foreground pl-3 text-sm">{e.finding}</p>
        {watch ? (
          <Link
            href={watch}
            className="group inline-flex shrink-0 items-center gap-2 text-sm font-medium"
          >
            Watch a game
            <span className="flex size-8 items-center justify-center bg-foreground text-background transition-colors group-hover:bg-brand-purple">
              <ArrowUpRight className="size-4" />
            </span>
          </Link>
        ) : null}
      </div>
    </article>
  );
}

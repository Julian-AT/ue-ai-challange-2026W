"use client";

import Link from "next/link";
import { useState } from "react";
import { AgentBars } from "@/components/charts/agent-bars";
import { Segmented } from "@/components/charts/sliding-tabs";
import { agents } from "@/lib/data";
import { bars, measured } from "./metric-panel";
import { METRICS, type MetricKey } from "./metrics";

const GROUPS = [
  { id: "all", label: "All agents" },
  { id: "ours", label: "Group 187" },
  { id: "opponents", label: "Opponents" },
];

// Ratings print four digits per bar, so that card shows fewer bars to keep the labels inside them.
const CARDS: { key: MetricKey; color: string; href: string; shown: number }[] = [
  { key: "rating", color: "var(--brand-purple)", href: "/leaderboard", shown: 8 },
  { key: "loss", color: "var(--brand-yellow)", href: "/leaderboard#safety", shown: 12 },
  { key: "p99", color: "var(--brand-orange)", href: "/leaderboard#speed", shown: 12 },
];

export function HomeHighlights() {
  const [group, setGroup] = useState("all");
  const pool = agents.filter((a) =>
    group === "all" ? true : group === "ours" ? a.kind === "ours" : a.kind !== "ours",
  );
  return (
    <>
      <div className="mb-10 flex h-11 items-center">
        <div className="container overflow-x-auto">
          <Segmented options={GROUPS} value={group} onChange={setGroup} />
        </div>
      </div>
      <div className="container mb-16 grid gap-4 lg:mb-24 lg:grid-cols-3">
        {CARDS.map(({ key, color, href, shown }) => {
          const m = METRICS[key];
          const rows = measured(key, pool).slice(0, shown);
          return (
            <div key={key} className="relative rounded-lg border p-4">
              <div className="mb-3 flex items-baseline gap-2">
                <span aria-hidden className="size-4 shrink-0" style={{ background: color }} />
                <h3 className="text-2xl font-medium">
                  <Link href={href}>{m.title}</Link>
                </h3>
              </div>
              <p className="mb-4 text-xs text-neutral-500">{m.subtitle}</p>
              <AgentBars
                data={bars(key, rows)}
                height={250}
                format={m.format}
                metric={m.metric}
                domain={"max" in m ? [0, m.max] : undefined}
              />
            </div>
          );
        })}
      </div>
    </>
  );
}

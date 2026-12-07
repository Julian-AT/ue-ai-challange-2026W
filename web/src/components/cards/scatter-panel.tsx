"use client";

import { AgentScatter } from "@/components/charts/agent-scatter";
import { ChartPanel } from "@/components/charts/chart-panel";
import { agentColor } from "@/lib/colors";
import { agents } from "@/lib/data";

const GROUP = { ours: "Group 187", course: "Course", baseline: "Baseline", external: "External" };
const GROUP_COLOR = {
  ours: "var(--brand-purple)",
  course: "var(--brand-orange)",
  baseline: "var(--neutral-500)",
  external: "hsl(0 0% 9%)",
};

/** Rating against move time; the shaded corner is strong and fast. */
export function RatingVsSpeed({ id }: { id?: string }) {
  const rows = agents.filter((a) => a.rating !== null && a.medianP99MoveMs > 0);
  return (
    <ChartPanel
      id={id}
      title="Rating vs. move time"
      subtitle="Arena rating against median p99 move time (ms, log scale, emulated i5)"
      agents={rows}
      height={420}
      table={(sel) => ({
        columns: ["Agent", "Rating", "p99 move (ms)"],
        rows: rows
          .filter((a) => sel.has(a.spec))
          .map((a) => ({
            key: a.spec,
            cells: [a.name, (a.rating ?? 0).toFixed(0), a.medianP99MoveMs.toFixed(1)],
          })),
      })}
    >
      {(sel, height) => (
        <AgentScatter
          height={height}
          xLabel="p99 move time (ms, log scale)"
          yLabel="Arena rating"
          quadrant={{ xMax: 147, yMin: 1400 }}
          data={rows
            .filter((a) => sel.has(a.spec))
            .map((a) => ({
              spec: a.spec,
              label: a.name,
              group: GROUP[a.kind],
              color: a.kind === "ours" ? agentColor(a.spec) : GROUP_COLOR[a.kind],
              x: a.medianP99MoveMs,
              y: a.rating ?? 0,
            }))}
        />
      )}
    </ChartPanel>
  );
}

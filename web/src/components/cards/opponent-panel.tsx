"use client";

import { ChartPanel } from "@/components/charts/chart-panel";
import { NetChart, type NetDatum } from "@/components/charts/net-chart";
import { pct } from "@/lib/format";

/** One agent's net result against every opponent in the round robin. */
export function OpponentPanel({ name, data }: { name: string; data: NetDatum[] }) {
  return (
    <ChartPanel
      title={`${name} vs. each opponent`}
      subtitle="Net result: won minus lost, percentage points, 95% interval · Higher is better"
      table={() => ({
        columns: ["Opponent", "Won", "Lost", "Drawn", "Items", "Games"],
        rows: data.map((d) => ({
          key: d.key,
          cells: [d.label, pct(d.win), pct(d.loss), pct(d.draw), d.items.toFixed(2), d.games],
        })),
      })}
    >
      {(_, height) => <NetChart data={data} height={Math.max(height, data.length * 34 + 40)} />}
    </ChartPanel>
  );
}

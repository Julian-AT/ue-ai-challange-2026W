"use client";

import { AgentBars, type BarDatum } from "@/components/charts/agent-bars";
import { ChartPanel } from "@/components/charts/chart-panel";
import { agentColor } from "@/lib/colors";
import { agents } from "@/lib/data";
import type { AgentRow } from "@/types/data";
import { extraRows, METRICS, type MetricKey } from "./metrics";

export function measured(key: MetricKey, pool: AgentRow[] = agents): AgentRow[] {
  const m = METRICS[key];
  return pool
    .filter((a) => m.value(a) !== null)
    .sort((a, b) => {
      const d = (m.value(a) ?? 0) - (m.value(b) ?? 0);
      return m.lowerBetter ? d : -d;
    });
}

export function bars(key: MetricKey, rows: AgentRow[]): BarDatum[] {
  const m = METRICS[key];
  return rows.map((a) => {
    const ci = "ci" in m ? m.ci(a) : null;
    return {
      spec: a.spec,
      label: a.name,
      kind: a.kind,
      value: m.value(a) ?? 0,
      color: agentColor(a.spec),
      low: ci?.[0],
      high: ci?.[1],
      extra: extraRows(a),
    };
  });
}

/** One agent metric as a chart card panel with picker, table view and tooltips. */
export function MetricPanel({
  metric,
  id,
  href,
  pool,
  shown,
}: {
  metric: MetricKey;
  id?: string;
  href?: string;
  pool?: string[];
  /** Bars drawn at first; the picker adds the rest. All when unset. */
  shown?: number;
}) {
  const m = METRICS[metric];
  const rows = measured(metric, pool ? agents.filter((a) => pool.includes(a.spec)) : agents);
  return (
    <ChartPanel
      id={id}
      title={m.title}
      href={href}
      subtitle={m.subtitle}
      agents={rows}
      initial={shown ? rows.slice(0, shown).map((a) => a.spec) : undefined}
      table={(sel) => ({
        columns: ["Agent", m.metric, "Games"],
        rows: rows
          .filter((a) => sel.has(a.spec))
          .map((a) => ({
            key: a.spec,
            cells: [a.name, m.format(m.value(a) ?? 0), a.games],
          })),
      })}
    >
      {(sel, height) => (
        <AgentBars
          data={bars(
            metric,
            rows.filter((a) => sel.has(a.spec)),
          )}
          height={height}
          format={m.format}
          metric={m.metric}
          domain={"max" in m ? [0, m.max] : undefined}
        />
      )}
    </ChartPanel>
  );
}

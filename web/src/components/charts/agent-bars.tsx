"use client";

import { useState } from "react";
import {
  Bar,
  BarChart,
  type BarShapeProps,
  CartesianGrid,
  ErrorBar,
  Tooltip,
  XAxis,
  type XAxisTickContentProps,
  YAxis,
} from "recharts";
import { AgentGlyph } from "@/components/site/agent-glyph";
import { ChartContainer } from "@/components/ui/chart";
import type { AgentKind } from "@/types/data";

export interface BarDatum {
  spec: string;
  label: string;
  kind: AgentKind;
  value: number;
  color: string;
  low?: number;
  high?: number;
  hatched?: boolean;
  extra?: [string, string][];
}

type Row = BarDatum & { err: [number, number] };

const LABEL_SPACE = 116;
const INSIDE_MIN = 20;

function Tick({ x, y, index, rows }: XAxisTickContentProps & { rows: Row[] }) {
  const row = rows[index];
  if (!row) return null;
  return (
    <g transform={`translate(${x},${y})`}>
      <AgentGlyph kind={row.kind} x={-7} y={6} width={14} height={14} color="var(--foreground)" />
      <text
        x={0}
        y={0}
        dy={34}
        dx={4}
        textAnchor="end"
        fontSize={11}
        fill="var(--foreground)"
        transform="rotate(-45, 0, 34)"
      >
        {row.label}
      </text>
    </g>
  );
}

function TooltipCard({
  active,
  payload,
  format,
  metric,
}: {
  active?: boolean;
  payload?: { payload: Row }[];
  format: (v: number) => string;
  metric: string;
}) {
  const row = active ? payload?.[0]?.payload : undefined;
  if (!row) return null;
  return (
    <div className="min-w-48 rounded-lg border bg-popover px-3 py-2.5 text-xs shadow-md">
      <div className="mb-2 flex items-center gap-2 text-sm font-medium">
        <span className="size-2.5 rounded-sm" style={{ background: row.color }} />
        {row.label}
      </div>
      <div className="flex justify-between gap-6">
        <span className="text-neutral-500">{metric}</span>
        <span className="font-medium tabular-nums">{format(row.value)}</span>
      </div>
      {row.low !== undefined && row.high !== undefined ? (
        <div className="flex justify-between gap-6">
          <span className="text-neutral-500">95% interval</span>
          <span className="tabular-nums">
            {format(row.low)} to {format(row.high)}
          </span>
        </div>
      ) : null}
      {row.extra?.map(([k, v]) => (
        <div key={k} className="flex justify-between gap-6">
          <span className="text-neutral-500">{k}</span>
          <span className="tabular-nums">{v}</span>
        </div>
      ))}
    </div>
  );
}

/** Vertical bars per agent in the artificialanalysis.ai style. */
export function AgentBars({
  data,
  height,
  format = (v) => v.toFixed(0),
  metric,
  domain,
}: {
  data: BarDatum[];
  height: number;
  format?: (v: number) => string;
  metric: string;
  domain?: [number, number];
}) {
  const [hover, setHover] = useState<number | null>(null);
  const rows: Row[] = data.map((d) => ({
    ...d,
    err: [d.low !== undefined ? d.value - d.low : 0, d.high !== undefined ? d.high - d.value : 0],
  }));
  const hasCi = data.some((d) => d.low !== undefined);
  return (
    <ChartContainer config={{}} className="aspect-auto w-full" style={{ height }}>
      <BarChart
        data={rows}
        margin={{ top: 20, right: 8, bottom: 0, left: 36 }}
        barCategoryGap="18%"
        onMouseLeave={() => setHover(null)}
      >
        <CartesianGrid vertical={false} strokeDasharray="2 4" stroke="var(--neutral-200)" />
        <YAxis hide domain={domain ?? [0, "auto"]} />
        <XAxis
          dataKey="label"
          interval={0}
          tickLine={false}
          axisLine={{ stroke: "var(--neutral-200)" }}
          height={LABEL_SPACE}
          tick={(props) => <Tick {...props} rows={rows} />}
        />
        <Tooltip
          cursor={false}
          isAnimationActive={false}
          content={<TooltipCard format={format} metric={metric} />}
        />
        <Bar
          dataKey="value"
          isAnimationActive={false}
          maxBarSize={60}
          onMouseEnter={(_, index) => setHover(index)}
          shape={(props: BarShapeProps) => {
            const row = rows[props.index];
            const dim = hover !== null && hover !== props.index;
            const text = row ? format(row.value) : "";
            const size = Math.min(11, (props.width + 2) / (text.length * 0.62));
            return (
              <g opacity={dim ? 0.35 : 1} style={{ transition: "opacity 120ms" }}>
                <rect
                  x={props.x}
                  y={props.y}
                  width={props.width}
                  height={props.height}
                  fill={row?.color}
                  rx={1}
                />
                {size >= 7 ? (
                  <text
                    x={props.x + props.width / 2}
                    y={props.height >= INSIDE_MIN ? props.y + 14 : props.y - 5}
                    textAnchor="middle"
                    fontSize={size}
                    fill={props.height >= INSIDE_MIN ? "white" : "var(--foreground)"}
                  >
                    {text}
                  </text>
                ) : null}
                {row?.hatched ? (
                  <rect
                    x={props.x}
                    y={props.y}
                    width={props.width}
                    height={props.height}
                    fill="url(#checker)"
                  />
                ) : null}
              </g>
            );
          }}
        >
          {hasCi ? (
            <ErrorBar dataKey="err" width={4} stroke="var(--foreground)" strokeOpacity={0.5} />
          ) : null}
        </Bar>
        <defs>
          <pattern id="checker" width="6" height="6" patternUnits="userSpaceOnUse">
            <rect width="3" height="3" fill="white" opacity="0.35" />
            <rect x="3" y="3" width="3" height="3" fill="white" opacity="0.35" />
          </pattern>
        </defs>
      </BarChart>
    </ChartContainer>
  );
}

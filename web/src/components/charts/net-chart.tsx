"use client";

import { useState } from "react";
import {
  Bar,
  BarChart,
  type BarShapeProps,
  CartesianGrid,
  ReferenceLine,
  Tooltip,
  useXAxisScale,
  XAxis,
  YAxis,
} from "recharts";
import { ChartContainer } from "@/components/ui/chart";
import { barPath } from "@/lib/bar-path";
import { pct } from "@/lib/format";

export interface NetDatum {
  key: string;
  label: string;
  color: string;
  win: number;
  loss: number;
  draw: number;
  games: number;
  items: number;
  low: number;
  high: number;
}

type Row = NetDatum & { net: number };

const signed = (v: number) => `${v > 0 ? "+" : ""}${Math.round(v * 100)}`;

function TooltipCard({ active, payload }: { active?: boolean; payload?: { payload: Row }[] }) {
  const r = active ? payload?.[0]?.payload : undefined;
  if (!r) return null;
  const rows: [string, string][] = [
    ["Net (won minus lost)", `${signed(r.net)} pts`],
    ["95% interval", `${signed(r.low)} to ${signed(r.high)}`],
    ["Won", pct(r.win)],
    ["Lost", pct(r.loss)],
    ["Drawn", pct(r.draw)],
    ["Items per game", r.items.toFixed(1)],
    ["Games", String(r.games)],
  ];
  return (
    <div className="min-w-52 rounded-lg border bg-popover px-3 py-2.5 text-xs shadow-md">
      <div className="mb-2 flex items-center gap-2 text-sm font-medium">
        <span className="size-2.5 rounded-sm" style={{ background: r.color }} />
        {r.label}
      </div>
      {rows.map(([k, v]) => (
        <div key={k} className="flex justify-between gap-6">
          <span className="text-neutral-500">{k}</span>
          <span className="tabular-nums">{v}</span>
        </div>
      ))}
    </div>
  );
}

function NetBar({ bar, row, dim }: { bar: BarShapeProps; row: Row | undefined; dim: boolean }) {
  const scale = useXAxisScale();
  const x = bar.width < 0 ? bar.x + bar.width : bar.x;
  const mid = bar.y + bar.height / 2;
  const low = row && scale ? scale(row.low) : undefined;
  const high = row && scale ? scale(row.high) : undefined;
  return (
    <g opacity={dim ? 0.35 : 1} style={{ transition: "opacity 120ms" }}>
      <path
        d={barPath(x, bar.y, Math.abs(bar.width), bar.height, bar.width < 0 ? "left" : "right")}
        fill={row?.color}
      />
      {low !== undefined && high !== undefined ? (
        <g stroke="var(--foreground)" strokeOpacity={0.6} strokeWidth={1}>
          <line x1={low} x2={high} y1={mid} y2={mid} />
          <line x1={low} x2={low} y1={mid - 4} y2={mid + 4} />
          <line x1={high} x2={high} y1={mid - 4} y2={mid + 4} />
        </g>
      ) : null}
      {row ? (
        <text
          x={
            row.net >= 0
              ? Math.max(x + Math.abs(bar.width), high ?? 0) + 6
              : Math.min(x, low ?? x) - 6
          }
          y={mid}
          dy="0.35em"
          textAnchor={row.net >= 0 ? "start" : "end"}
          fontSize={11}
          fill="var(--neutral-600)"
        >
          {signed(row.net)}
        </text>
      ) : null}
    </g>
  );
}

/** Wins minus losses per row, centred on zero, with the 95% interval. */
export function NetChart({ data, height }: { data: NetDatum[]; height?: number }) {
  const [hover, setHover] = useState<number | null>(null);
  const rows: Row[] = data.map((d) => {
    return { ...d, net: d.win - d.loss };
  });
  const lows = Math.min(0, ...rows.map((r) => r.low));
  const highs = Math.max(0.1, ...rows.map((r) => r.high));
  const step = highs - lows > 0.5 ? 0.25 : 0.1;
  const snap = (v: number, round: (x: number) => number) =>
    Math.max(-1, Math.min(1, round(v / step) * step));
  const lo = snap(lows, Math.floor);
  const hi = snap(highs, Math.ceil);
  const ticks = Array.from({ length: Math.round((hi - lo) / step) + 1 }, (_, i) => lo + i * step);
  const h = height ?? Math.max(120, rows.length * 34 + 40);
  return (
    <ChartContainer config={{}} className="aspect-auto w-full" style={{ height: h }}>
      <BarChart
        data={rows}
        layout="vertical"
        margin={{ top: 4, right: 56, bottom: 4, left: 8 }}
        onMouseLeave={() => setHover(null)}
      >
        <CartesianGrid horizontal={false} strokeDasharray="2 4" stroke="var(--neutral-200)" />
        <XAxis
          type="number"
          domain={[lo, hi]}
          ticks={ticks}
          tickFormatter={signed}
          tickLine={false}
          axisLine={false}
          fontSize={11}
        />
        <YAxis
          type="category"
          dataKey="label"
          width={210}
          tickLine={false}
          axisLine={false}
          fontSize={12}
          tick={{ fill: "var(--foreground)" }}
        />
        <ReferenceLine x={0} stroke="var(--foreground)" strokeOpacity={0.6} />
        <Tooltip cursor={false} isAnimationActive={false} content={<TooltipCard />} />
        <Bar
          dataKey="net"
          isAnimationActive={false}
          maxBarSize={20}
          onMouseEnter={(_, index) => setHover(index)}
          shape={(p: BarShapeProps) => (
            <NetBar bar={p} row={rows[p.index]} dim={hover !== null && hover !== p.index} />
          )}
        ></Bar>
      </BarChart>
    </ChartContainer>
  );
}

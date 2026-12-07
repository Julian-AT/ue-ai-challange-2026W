"use client";

import { useState } from "react";
import {
  CartesianGrid,
  LabelList,
  ReferenceArea,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartContainer } from "@/components/ui/chart";
import { paretoFront } from "@/lib/pareto";
import { cn } from "@/lib/utils";

export interface ScatterDatum {
  spec: string;
  label: string;
  group: string;
  color: string;
  x: number;
  y: number;
}

function TooltipCard({
  active,
  payload,
  xLabel,
  yLabel,
}: {
  active?: boolean;
  payload?: { payload: ScatterDatum }[];
  xLabel: string;
  yLabel: string;
}) {
  const p = active ? payload?.[0]?.payload : undefined;
  if (!p?.label) return null;
  return (
    <div className="min-w-44 rounded-lg border bg-popover px-3 py-2.5 text-xs shadow-md">
      <div className="mb-2 flex items-center gap-2 text-sm font-medium">
        <span className="size-2.5 rounded-full" style={{ background: p.color }} />
        {p.label}
      </div>
      <div className="flex justify-between gap-6">
        <span className="text-neutral-500">{yLabel}</span>
        <span className="tabular-nums">{p.y.toFixed(0)}</span>
      </div>
      <div className="flex justify-between gap-6">
        <span className="text-neutral-500">{xLabel}</span>
        <span className="tabular-nums">{p.x.toFixed(1)}</span>
      </div>
    </div>
  );
}

/** Strength against a cost on a log axis, with the attractive corner and the Pareto line. */
export function AgentScatter({
  data,
  height,
  xLabel,
  yLabel,
  quadrant,
}: {
  data: ScatterDatum[];
  height: number;
  xLabel: string;
  yLabel: string;
  quadrant?: { xMax: number; yMin: number };
}) {
  const groups = [...new Map(data.map((d) => [d.group, d.color])).entries()];
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const shown = data.filter((d) => !hidden.has(d.group));
  const front = paretoFront(shown);
  const xs = data.map((d) => d.x);
  const ys = data.map((d) => d.y);
  const lo = 10 ** Math.floor(Math.log10(Math.min(...xs)));
  const hi = 10 ** Math.ceil(Math.log10(Math.max(...xs)));
  const xDomain: [number, number] = [lo, hi];
  const xTicks = Array.from(
    { length: Math.round(Math.log10(hi / lo)) + 1 },
    (_, i) => lo * 10 ** i,
  );
  const yDomain: [number, number] = [
    Math.floor((Math.min(...ys) - 100) / 250) * 250,
    Math.ceil((Math.max(...ys) + 100) / 250) * 250,
  ];
  const toggle = (g: string) => {
    const next = new Set(hidden);
    if (next.has(g)) next.delete(g);
    else next.add(g);
    setHidden(next);
  };
  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
        {quadrant ? (
          <span className="flex items-center gap-1.5">
            <span className="h-3 w-4 rounded-sm bg-quadrant" />
            Strong and within the time limit
          </span>
        ) : null}
        <span className="flex items-center gap-1.5">
          <span className="w-4 border-t-2 border-dotted border-foreground" />
          Pareto line
        </span>
      </div>
      <div className="mb-2 flex flex-wrap gap-x-1 text-sm">
        {groups.map(([g, color]) => (
          <button
            key={g}
            type="button"
            onClick={() => toggle(g)}
            className={cn(
              "flex items-center gap-1.5 rounded px-1.5 py-0.5 transition-opacity hover:bg-neutral-50",
              hidden.has(g) && "opacity-40",
            )}
          >
            <span className="size-2 rounded-full" style={{ background: color }} />
            {g}
          </button>
        ))}
      </div>
      <ChartContainer config={{}} className="aspect-auto w-full" style={{ height }}>
        <ScatterChart margin={{ top: 12, right: 24, bottom: 28, left: 12 }}>
          <CartesianGrid strokeDasharray="2 4" stroke="var(--neutral-200)" />
          {quadrant ? (
            <ReferenceArea
              x1={xDomain[0]}
              x2={quadrant.xMax}
              y1={quadrant.yMin}
              y2={yDomain[1]}
              fill="var(--quadrant)"
              fillOpacity={1}
              strokeOpacity={0}
            />
          ) : null}
          <XAxis
            type="number"
            dataKey="x"
            scale="log"
            domain={xDomain}
            ticks={xTicks}
            tickLine={false}
            fontSize={11}
            tickFormatter={(v: number) => (v < 1 ? String(Number(v.toPrecision(1))) : v.toFixed(0))}
            label={{ value: xLabel, position: "insideBottom", offset: -18, fontSize: 12 }}
          />
          <YAxis
            type="number"
            dataKey="y"
            domain={yDomain}
            tickLine={false}
            fontSize={11}
            width={48}
            label={{ value: yLabel, angle: -90, position: "insideLeft", fontSize: 12 }}
          />
          <Tooltip
            cursor={false}
            isAnimationActive={false}
            content={<TooltipCard xLabel={xLabel} yLabel={yLabel} />}
          />
          <Scatter
            data={front}
            line={{ stroke: "var(--foreground)", strokeDasharray: "2 3", strokeWidth: 1.5 }}
            shape={() => <g />}
            isAnimationActive={false}
            legendType="none"
          />
          <Scatter
            data={shown}
            isAnimationActive={false}
            shape={(props: { cx?: number; cy?: number; payload?: ScatterDatum }) => (
              <circle
                cx={props.cx}
                cy={props.cy}
                r={6}
                fill={props.payload?.color}
                stroke="var(--background)"
                strokeWidth={1.5}
                className="transition-[r] hover:[r:8]"
              />
            )}
          >
            <LabelList
              dataKey="label"
              position="right"
              offset={9}
              fontSize={11}
              fill="var(--foreground)"
            />
          </Scatter>
        </ScatterChart>
      </ChartContainer>
    </div>
  );
}

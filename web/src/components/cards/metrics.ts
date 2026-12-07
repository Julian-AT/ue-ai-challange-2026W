import { pct } from "@/lib/format";
import type { AgentRow } from "@/types/data";

export interface Metric {
  title: string;
  subtitle: string;
  metric: string;
  lowerBetter: boolean;
  value: (a: AgentRow) => number | null;
  format: (v: number) => string;
  ci?: (a: AgentRow) => [number, number] | null;
  max?: number;
}

const percent = (v: number) => `${Math.round(v * 100)}`;
const ms = (v: number) => (v < 10 ? v.toFixed(1) : v.toFixed(0));

export const METRICS = {
  rating: {
    title: "Arena rating",
    subtitle: "Bradley-Terry rating on an Elo scale, SimpleAgent = 1000 · Higher is better",
    metric: "Rating",
    lowerBetter: false,
    value: (a) => a.rating,
    format: (v) => v.toFixed(0),
    ci: (a) =>
      a.ratingCi[0] !== null && a.ratingCi[1] !== null ? [a.ratingCi[0], a.ratingCi[1]] : null,
  },
  win: {
    title: "Win rate",
    subtitle: "Share of round-robin games won (%) · Higher is better",
    metric: "Won",
    lowerBetter: false,
    value: (a) => (a.games ? a.win : null),
    format: percent,
    max: 1,
  },
  loss: {
    title: "Loss rate",
    subtitle: "Share of round-robin games lost (%), killed or self-destructed · Lower is better",
    metric: "Lost",
    lowerBetter: true,
    value: (a) => (a.games ? a.loss : null),
    format: percent,
    max: 1,
  },
  draw: {
    title: "Draw rate",
    subtitle: "Share of games without a single survivor after 800 steps or both dead (%)",
    metric: "Drawn",
    lowerBetter: true,
    value: (a) => (a.games ? a.draw : null),
    format: percent,
    max: 1,
  },
  items: {
    title: "Items per game",
    subtitle: "Power-ups collected per game, the tournament tiebreak · Higher is better",
    metric: "Items",
    lowerBetter: false,
    value: (a) => (a.games ? a.items : null),
    format: (v) => v.toFixed(1),
  },
  p99: {
    title: "Move time",
    subtitle:
      "Median over games of the 99th percentile move time (ms, emulated i5) · Lower is better",
    metric: "p99 move",
    lowerBetter: true,
    value: (a) => (a.games && a.medianP99MoveMs > 0 ? a.medianP99MoveMs : null),
    format: ms,
  },
  worst: {
    title: "Slowest move",
    subtitle:
      "Slowest single move in any game (ms); the emulated limit is 147 ms · Lower is better",
    metric: "Slowest move",
    lowerBetter: true,
    value: (a) => (a.games ? a.maxMoveMs : null),
    format: ms,
  },
  memory: {
    title: "Memory",
    subtitle:
      "Peak memory of a process running the agent, the engine and SimpleAgent (MB) · Lower is better",
    metric: "Peak RSS",
    lowerBetter: true,
    value: (a) => a.peakRssMb ?? null,
    format: (v) => v.toFixed(0),
  },
} satisfies Record<string, Metric>;

export type MetricKey = keyof typeof METRICS;

export function extraRows(a: AgentRow): [string, string][] {
  return [
    ["Games", String(a.games)],
    ["Won / lost", `${pct(a.win, 0)} / ${pct(a.loss, 0)}`],
  ];
}

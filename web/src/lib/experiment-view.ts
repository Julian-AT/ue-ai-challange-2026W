import type { NetDatum } from "@/components/charts/net-chart";
import { agentColor } from "@/lib/colors";
import { agentName } from "@/lib/data";
import { netInterval } from "@/lib/stats";
import type { Experiment, ExperimentRow } from "@/types/data";

const BASELINE = "hsl(0 0% 64%)";

export interface ResultGroup {
  id: string;
  label: string;
  bars: NetDatum[];
}

function datum(r: ExperimentRow, label: string, color: string): NetDatum {
  const [low, high] = netInterval(r);
  return {
    key: `${r.variant}|${r.opponent}|${r.timeScale}`,
    label,
    color,
    win: r.win,
    loss: r.loss,
    draw: r.draw,
    games: r.games,
    items: r.items,
    low,
    high,
  };
}

/**
 * Chart groups for one experiment. One variant: a single chart over its opponents.
 * Several: one chart per opponent with a bar per variant, the first variant grey as the baseline.
 */
export function resultGroups(e: Experiment): ResultGroup[] {
  const labels = e.variants.map((v) => v.label);
  if (labels.length === 1) {
    return [
      {
        id: "all",
        label: `${labels[0]} vs. each opponent`,
        bars: e.rows.map((r) => datum(r, agentName(r.opponent), agentColor(r.opponent))),
      },
    ];
  }
  const opponents = [...new Set(e.rows.map((r) => r.opponent))];
  return opponents.map((opponent) => ({
    id: opponent,
    label: `vs. ${agentName(opponent)}`,
    bars: labels.flatMap((label, i) =>
      e.rows
        .filter((r) => r.variant === label && r.opponent === opponent)
        .map((r) => datum(r, label, i === 0 ? BASELINE : "var(--brand-purple)")),
    ),
  }));
}

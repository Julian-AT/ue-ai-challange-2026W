import { describe, expect, it } from "vitest";
import { resultGroups } from "@/lib/experiment-view";
import type { Experiment, ExperimentRow } from "@/types/data";

function row(variant: string, opponent: string, wins: number, losses: number): ExperimentRow {
  const games = 10;
  return {
    variant,
    opponent,
    timeScale: 3.4,
    games,
    wins,
    losses,
    draws: games - wins - losses,
    bothDead: 0,
    win: wins / games,
    loss: losses / games,
    draw: (games - wins - losses) / games,
    winCi: [0, 1],
    lossCi: [0, 1],
    items: 1,
    opponentItems: 1,
    maxMoveMs: 1,
    overruns: 0,
    errors: 0,
  };
}

function experiment(labels: string[], rows: ExperimentRow[]): Experiment {
  return {
    id: "x",
    title: "x",
    question: "",
    decision: "adopted",
    finding: "",
    variants: labels.map((label) => ({ label, spec: label, timeScale: 3.4 })),
    rows,
  };
}

describe("resultGroups", () => {
  it("puts a single variant into one chart over its opponents", () => {
    const groups = resultGroups(
      experiment(["A"], [row("A", "simple", 6, 2), row("A", "vsa", 9, 0)]),
    );
    expect(groups).toHaveLength(1);
    expect(groups[0]?.bars.map((b) => b.key)).toEqual(["A|simple|3.4", "A|vsa|3.4"]);
  });

  it("makes one chart per opponent with variants in registry order", () => {
    const groups = resultGroups(
      experiment(
        ["Base", "New"],
        [row("New", "simple", 7, 1), row("Base", "simple", 5, 3), row("Base", "vsa", 9, 0)],
      ),
    );
    expect(groups.map((g) => g.id)).toEqual(["simple", "vsa"]);
    expect(groups[0]?.bars.map((b) => b.label)).toEqual(["Base", "New"]);
    expect(groups[0]?.bars[0]?.color).not.toEqual(groups[0]?.bars[1]?.color);
  });

  it("carries a net interval around the net result", () => {
    const [group] = resultGroups(experiment(["A"], [row("A", "simple", 6, 2)]));
    const bar = group?.bars[0];
    expect(bar).toBeDefined();
    if (!bar) return;
    expect(bar.low).toBeLessThan(0.4);
    expect(bar.high).toBeGreaterThan(0.4);
  });
});

describe("net interval", () => {
  it("stays within -100 and +100 points", () => {
    const [group] = resultGroups(experiment(["A"], [row("A", "simple", 9, 0)]));
    expect(group?.bars[0]?.high).toBeLessThanOrEqual(1);
  });
});

import { describe, expect, it } from "vitest";
import { filterAgents, sortAgents } from "@/lib/leaderboard";
import type { AgentRow } from "@/types/data";

function agent(
  spec: string,
  name: string,
  rating: number | null,
  kind: AgentRow["kind"],
): AgentRow {
  return {
    spec,
    name,
    kind,
    summary: "",
    rating,
    ratingCi: [null, null],
    games: rating === null ? 0 : 10,
    win: 0,
    loss: 0,
    draw: 0,
    items: 0,
    maxMoveMs: 0,
    medianP99MoveMs: 0,
    overruns: 0,
  };
}

const rows = [
  agent("simple", "SimpleAgent", 1000, "course"),
  agent("snap:s7", "G187 S7", 1900, "ours"),
  agent("frankfurt", "frankfurt", null, "external"),
  agent("snap:s1", "G187 S1", 1300, "ours"),
];

describe("sortAgents", () => {
  it("sorts by rating, descending", () => {
    expect(sortAgents(rows, "rating", "desc").map((a) => a.spec)).toEqual([
      "snap:s7",
      "snap:s1",
      "simple",
      "frankfurt",
    ]);
  });

  it("keeps unrated agents last when ascending", () => {
    expect(sortAgents(rows, "rating", "asc").map((a) => a.spec)).toEqual([
      "simple",
      "snap:s1",
      "snap:s7",
      "frankfurt",
    ]);
  });

  it("sorts names case-insensitively", () => {
    expect(sortAgents(rows, "name", "asc").map((a) => a.name)).toEqual([
      "frankfurt",
      "G187 S1",
      "G187 S7",
      "SimpleAgent",
    ]);
  });
});

describe("filterAgents", () => {
  it("matches every word against name and spec", () => {
    expect(filterAgents(rows, "g187 s7", "all").map((a) => a.spec)).toEqual(["snap:s7"]);
    expect(filterAgents(rows, "snap", "all")).toHaveLength(2);
  });

  it("filters by kind", () => {
    expect(filterAgents(rows, "", "course").map((a) => a.spec)).toEqual(["simple"]);
  });
});

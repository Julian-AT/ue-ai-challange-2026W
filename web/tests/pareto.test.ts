import { describe, expect, it } from "vitest";
import { paretoFront } from "@/lib/pareto";

describe("paretoFront", () => {
  it("keeps points that are faster or stronger than every point before them", () => {
    const points = [
      { x: 1, y: 900 },
      { x: 2, y: 1500 },
      { x: 3, y: 1400 },
      { x: 50, y: 1900 },
      { x: 60, y: 1800 },
    ];
    expect(paretoFront(points).map((p) => p.x)).toEqual([1, 2, 50]);
  });

  it("prefers the stronger of two equally fast points", () => {
    expect(
      paretoFront([
        { x: 5, y: 1 },
        { x: 5, y: 3 },
      ]),
    ).toEqual([{ x: 5, y: 3 }]);
  });

  it("is empty for no points", () => {
    expect(paretoFront([])).toEqual([]);
  });
});

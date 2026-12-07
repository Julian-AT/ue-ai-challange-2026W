import { describe, expect, it } from "vitest";
import { barPath } from "@/lib/bar-path";

describe("barPath", () => {
  it("rounds only the top corners of a column, like artificialanalysis.ai", () => {
    expect(barPath(24, 34, 25, 149, "top")).toBe(
      "M24,183L24,38A4,4,0,0,1,28,34L45,34A4,4,0,0,1,49,38L49,183Z",
    );
  });

  it("shrinks the radius for a bar shorter than it", () => {
    expect(barPath(0, 10, 20, 2, "top")).toContain("A2,2,0,0,1,2,10");
  });

  it("rounds the outer end of a row in either direction", () => {
    expect(barPath(0, 0, 50, 10, "right")).toBe(
      "M0,0L46,0A4,4,0,0,1,50,4L50,6A4,4,0,0,1,46,10L0,10Z",
    );
    expect(barPath(0, 0, 50, 10, "left")).toBe("M50,0L50,10L4,10A4,4,0,0,1,0,6L0,4A4,4,0,0,1,4,0Z");
  });

  it("draws nothing for an empty bar", () => {
    expect(barPath(0, 0, 0, 10, "top")).toBe("");
  });
});

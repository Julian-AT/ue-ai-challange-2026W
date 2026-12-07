import { describe, expect, it } from "vitest";
import { cellKind, delayMs, EMPTY, type Frame, needsStep, outcome, playback } from "@/lib/board";

function frame(step: number, done = false, alive: [boolean, boolean] = [true, true]): Frame {
  return {
    step,
    board: [[0]],
    agents: alive.map((a) => ({ pos: [0, 0], alive: a, ammo: 1, strength: 2, kick: false })),
    bombs: [],
    flames: [],
    done,
  };
}

describe("cellKind", () => {
  it("maps pommerman board values", () => {
    expect(cellKind(1)).toBe("rigid");
    expect(cellKind(2)).toBe("wood");
    expect(cellKind(8)).toBe("kick");
    expect(cellKind(10)).toBe("agent");
    expect(cellKind(13)).toBe("agent");
  });
});

describe("outcome", () => {
  it("is running until the game is done", () => {
    expect(outcome(frame(3))).toEqual({ kind: "running" });
  });
  it("names the only survivor", () => {
    expect(outcome(frame(9, true, [false, true]))).toEqual({ kind: "win", seat: 1 });
  });
  it("is a draw when both or neither survive", () => {
    expect(outcome(frame(800, true, [true, true]))).toEqual({ kind: "draw" });
    expect(outcome(frame(40, true, [false, false]))).toEqual({ kind: "draw" });
  });
});

describe("playback", () => {
  it("follows the newest live frame only when watching the end", () => {
    let s = playback(EMPTY, { type: "append", frame: frame(0), notes: [], ms: [] });
    s = playback(s, { type: "append", frame: frame(1), notes: [], ms: [] });
    expect(s.index).toBe(1);
    s = playback(s, { type: "seek", index: 0 });
    s = playback(s, { type: "append", frame: frame(2), notes: [], ms: [] });
    expect(s.index).toBe(0);
    expect(s.frames).toHaveLength(3);
  });

  it("stops playing at the final frame", () => {
    let s = playback(EMPTY, { type: "load", frames: [frame(0), frame(1, true)] });
    s = playback(s, { type: "play" });
    s = playback(s, { type: "advance" });
    expect(s.index).toBe(1);
    expect(s.playing).toBe(true);
    s = playback(s, { type: "advance" });
    expect(s.playing).toBe(false);
  });

  it("clamps seeks", () => {
    const s = playback(EMPTY, { type: "load", frames: [frame(0), frame(1)] });
    expect(playback(s, { type: "seek", index: 99 }).index).toBe(1);
    expect(playback(s, { type: "seek", index: -3 }).index).toBe(0);
  });

  it("asks the worker for a step only at the live end of an unfinished game", () => {
    let s = playback(EMPTY, { type: "append", frame: frame(0), notes: [], ms: [] });
    expect(needsStep(s)).toBe(false);
    s = playback(s, { type: "play" });
    expect(needsStep(s)).toBe(true);
    s = playback(s, { type: "append", frame: frame(1, true), notes: [], ms: [] });
    expect(needsStep(s)).toBe(false);
  });
});

describe("delayMs", () => {
  it("is zero at max speed", () => {
    expect(delayMs(4)).toBe(250);
    expect(delayMs(Number.POSITIVE_INFINITY)).toBe(0);
  });
});

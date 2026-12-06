export interface AgentState {
  pos: [number, number];
  alive: boolean;
  ammo: number;
  strength: number;
  kick: boolean;
}

export interface Frame {
  step: number;
  board: number[][];
  agents: AgentState[];
  bombs: { pos: [number, number]; life: number; strength: number; owner: number; moving: number }[];
  flames: { pos: [number, number]; life: number }[];
  done: boolean;
}

export interface Note {
  action: number;
  depth: number;
  contact: boolean;
  hunting: boolean;
  ms: number;
  tiers: Record<string, number[]>;
  value: Record<string, number>;
  kill: Record<string, boolean>;
}

export interface StartState {
  board: string;
  items: [number, number, number][];
}

export interface RecordedGame extends StartState {
  specs: [string, string];
  seed: number;
  steps: number;
  alive: [boolean, boolean];
  items: [number, number, number][];
  actions: [string, string];
}

export interface ReplayIndexEntry {
  key: string;
  agents: [string, string];
  games: number;
}

export const ACTIONS = ["Stop", "Up", "Down", "Left", "Right", "Bomb"] as const;

export type Cell =
  | "passage"
  | "rigid"
  | "wood"
  | "bomb"
  | "flames"
  | "fog"
  | "extraBomb"
  | "range"
  | "kick"
  | "agent";

const CELLS: Cell[] = [
  "passage",
  "rigid",
  "wood",
  "bomb",
  "flames",
  "fog",
  "extraBomb",
  "range",
  "kick",
  "agent",
];

export function cellKind(value: number): Cell {
  return value >= 10 ? "agent" : (CELLS[value] ?? "passage");
}

export type Outcome = { kind: "running" } | { kind: "win"; seat: number } | { kind: "draw" };

export function outcome(frame: Frame): Outcome {
  if (!frame.done) return { kind: "running" };
  const alive = frame.agents.flatMap((a, i) => (a.alive ? [i] : []));
  return alive.length === 1 ? { kind: "win", seat: alive[0] } : { kind: "draw" };
}

export function recordedOutcome(game: RecordedGame): Outcome {
  const alive = game.alive.flatMap((a, i) => (a ? [i] : []));
  return alive.length === 1 ? { kind: "win", seat: alive[0] } : { kind: "draw" };
}

export const SPEEDS = [
  { label: "1x", stepsPerSecond: 4 },
  { label: "2x", stepsPerSecond: 8 },
  { label: "5x", stepsPerSecond: 20 },
  { label: "20x", stepsPerSecond: 80 },
  { label: "Max", stepsPerSecond: Number.POSITIVE_INFINITY },
] as const;

export function delayMs(stepsPerSecond: number): number {
  return Number.isFinite(stepsPerSecond) ? 1000 / stepsPerSecond : 0;
}

export interface Playback {
  frames: Frame[];
  notes: (Note | null)[][];
  ms: number[][];
  index: number;
  playing: boolean;
}

export type PlaybackAction =
  | { type: "reset" }
  | { type: "load"; frames: Frame[] }
  | { type: "append"; frame: Frame; notes: (Note | null)[]; ms: number[] }
  | { type: "seek"; index: number }
  | { type: "advance" }
  | { type: "play" }
  | { type: "pause" };

export const EMPTY: Playback = { frames: [], notes: [], ms: [], index: 0, playing: false };

export function playback(state: Playback, action: PlaybackAction): Playback {
  switch (action.type) {
    case "reset":
      return EMPTY;
    case "load":
      return { ...EMPTY, frames: action.frames, notes: action.frames.map(() => []) };
    case "append": {
      const following = state.index === state.frames.length - 1 || state.frames.length === 0;
      const frames = [...state.frames, action.frame];
      return {
        ...state,
        frames,
        notes: [...state.notes, action.notes],
        ms: [...state.ms, action.ms],
        index: following ? frames.length - 1 : state.index,
      };
    }
    case "seek":
      return {
        ...state,
        index: Math.max(0, Math.min(action.index, state.frames.length - 1)),
        playing: false,
      };
    case "advance": {
      const last = state.frames.length - 1;
      if (state.index >= last)
        return state.frames[last]?.done ? { ...state, playing: false } : state;
      return { ...state, index: state.index + 1 };
    }
    case "play":
      return { ...state, playing: true };
    case "pause":
      return { ...state, playing: false };
  }
}

export function needsStep(state: Playback): boolean {
  const last = state.frames.at(-1);
  return (
    state.playing && last !== undefined && !last.done && state.index === state.frames.length - 1
  );
}

export type AgentKind = "ours" | "course" | "baseline" | "external";

export interface AgentRow {
  spec: string;
  name: string;
  kind: AgentKind;
  summary: string;
  rating: number | null;
  ratingCi: [number | null, number | null];
  games: number;
  win: number;
  loss: number;
  draw: number;
  items: number;
  maxMoveMs: number;
  medianP99MoveMs: number;
  overruns: number;
  peakRssMb?: number | null;
  medianMoveMs?: number | null;
}

export interface Summary {
  games: number;
  wins: number;
  losses: number;
  draws: number;
  bothDead: number;
  win: number;
  loss: number;
  draw: number;
  winCi: [number, number];
  lossCi: [number, number];
  items: number;
  opponentItems: number;
  maxMoveMs: number;
  overruns: number;
  errors: number;
}

export interface Matrix {
  agents: string[];
  cells: (Summary | null)[][];
}

export interface ExperimentRow extends Summary {
  variant: string;
  opponent: string;
  timeScale: number | null;
}

export interface Experiment {
  id: string;
  title: string;
  question: string;
  decision: "adopted" | "rejected" | "reference" | "running" | "planned";
  finding: string;
  date?: string;
  variants: { label: string; spec: string; timeScale: number | null }[];
  rows: ExperimentRow[];
}

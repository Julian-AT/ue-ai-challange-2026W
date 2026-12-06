import type { AgentRow, Experiment, Matrix } from "@/types/data";
import agentsJson from "../../public/data/agents.json";
import experimentsJson from "../../public/data/experiments.json";
import matrixJson from "../../public/data/matrix.json";

export const agents = agentsJson as AgentRow[];
export const experiments = experimentsJson as Experiment[];
export const matrix = matrixJson as Matrix;

export function slug(spec: string): string {
  return spec.replace(/[^a-z0-9]+/gi, "-").toLowerCase();
}

export function agentBySlug(value: string): AgentRow | undefined {
  return agents.find((a) => slug(a.spec) === value);
}

export function agentName(spec: string): string {
  return agents.find((a) => a.spec === spec)?.name ?? spec;
}

export function rated(): AgentRow[] {
  return agents
    .filter((a) => a.rating !== null && a.games > 0)
    .sort((a, b) => (b.rating ?? 0) - (a.rating ?? 0));
}

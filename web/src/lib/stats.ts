import type { Summary } from "@/types/data";

export function netInterval(s: Summary): [number, number] {
  const n = Math.max(s.games, 1);
  const net = s.win - s.loss;
  const variance = (s.win + s.loss - net * net) / n;
  const half = 1.96 * Math.sqrt(Math.max(variance, 0));
  return [Math.max(-1, net - half), Math.min(1, net + half)];
}

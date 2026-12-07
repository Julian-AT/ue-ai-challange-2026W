import type { AgentKind, AgentRow } from "@/types/data";

export type SortKey =
  | "name"
  | "rating"
  | "win"
  | "loss"
  | "draw"
  | "items"
  | "medianMoveMs"
  | "medianP99MoveMs"
  | "maxMoveMs"
  | "overruns"
  | "peakRssMb"
  | "games";

export type SortDir = "asc" | "desc";

function value(a: AgentRow, key: SortKey): number | string | null {
  if (key === "name") return a.name.toLowerCase();
  const v = a[key];
  return v === undefined ? null : v;
}

/** Sort rows by a column; agents without a value always go last. */
export function sortAgents(rows: AgentRow[], key: SortKey, dir: SortDir): AgentRow[] {
  const sign = dir === "asc" ? 1 : -1;
  return [...rows].sort((a, b) => {
    const x = value(a, key);
    const y = value(b, key);
    if (x === null && y === null) return 0;
    if (x === null) return 1;
    if (y === null) return -1;
    if (x < y) return -sign;
    if (x > y) return sign;
    return 0;
  });
}

/** Keep rows whose name or spec contains every word of the query, of the given kind. */
export function filterAgents(rows: AgentRow[], query: string, kind: AgentKind | "all"): AgentRow[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  return rows.filter((a) => {
    if (kind !== "all" && a.kind !== kind) return false;
    const text = `${a.name} ${a.spec}`.toLowerCase();
    return words.every((w) => text.includes(w));
  });
}

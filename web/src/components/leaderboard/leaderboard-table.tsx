"use client";

import { ArrowDown, ArrowUp, ArrowUpDown, ArrowUpRight } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { AgentGlyph } from "@/components/site/agent-glyph";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger } from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { agentColor } from "@/lib/colors";
import { slug } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { filterAgents, type SortDir, type SortKey, sortAgents } from "@/lib/leaderboard";
import { cn } from "@/lib/utils";
import type { AgentKind, AgentRow } from "@/types/data";

interface Column {
  key: SortKey;
  label: string;
  unit?: string;
  group: string;
  cell: (a: AgentRow) => string;
  hint?: (a: AgentRow) => string | null;
}

const COLUMNS: Column[] = [
  {
    key: "rating",
    label: "Arena rating",
    group: "Strength",
    cell: (a) => num(a.rating),
    hint: (a) =>
      a.ratingCi[0] !== null ? `95%: ${num(a.ratingCi[0])} to ${num(a.ratingCi[1])}` : null,
  },
  { key: "win", label: "Won", unit: "%", group: "Strength", cell: (a) => pct(a.win) },
  { key: "loss", label: "Lost", unit: "%", group: "Safety", cell: (a) => pct(a.loss) },
  { key: "draw", label: "Drawn", unit: "%", group: "Safety", cell: (a) => pct(a.draw) },
  { key: "items", label: "Items", unit: "per game", group: "Items", cell: (a) => num(a.items, 2) },
  {
    key: "medianMoveMs",
    label: "Median move",
    unit: "ms",
    group: "Speed",
    cell: (a) => num(a.medianMoveMs, 1),
  },
  {
    key: "medianP99MoveMs",
    label: "p99 move",
    unit: "ms",
    group: "Speed",
    cell: (a) => num(a.medianP99MoveMs, 1),
  },
  {
    key: "maxMoveMs",
    label: "Slowest",
    unit: "ms",
    group: "Speed",
    cell: (a) => num(a.maxMoveMs, 1),
  },
  {
    key: "overruns",
    label: "Overruns",
    unit: "moves",
    group: "Speed",
    cell: (a) => String(a.overruns),
  },
  {
    key: "peakRssMb",
    label: "Peak memory",
    unit: "MB",
    group: "Resources",
    cell: (a) => num(a.peakRssMb, 0),
  },
  { key: "games", label: "Games", group: "Sample", cell: (a) => a.games.toLocaleString("en") },
];

const OPTIONAL = new Set<SortKey>(["peakRssMb", "medianMoveMs"]);

const KINDS: { id: AgentKind | "all"; label: string }[] = [
  { id: "all", label: "All" },
  { id: "ours", label: "Group 187" },
  { id: "course", label: "Course" },
  { id: "baseline", label: "Baseline" },
  { id: "external", label: "External" },
];

function SortIcon({ active, dir }: { active: boolean; dir: SortDir }) {
  if (!active) return <ArrowUpDown className="size-3.5 text-neutral-400" />;
  return dir === "desc" ? <ArrowDown className="size-3.5" /> : <ArrowUp className="size-3.5" />;
}

/** The leaderboard: filter, kind chip, grouped sortable columns, links per agent. */
export function LeaderboardTable({ rows }: { rows: AgentRow[] }) {
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState<AgentKind | "all">("all");
  const [sort, setSort] = useState<{ key: SortKey; dir: SortDir }>({ key: "rating", dir: "desc" });
  const columns = COLUMNS.filter(
    (c) => !OPTIONAL.has(c.key) || rows.some((a) => a[c.key as "peakRssMb" | "medianMoveMs"]),
  );
  const shown = sortAgents(filterAgents(rows, query, kind), sort.key, sort.dir);
  const groups = columns.reduce<{ name: string; span: number }[]>((acc, c) => {
    const last = acc.at(-1);
    if (last?.name === c.group) last.span += 1;
    else acc.push({ name: c.group, span: 1 });
    return acc;
  }, []);

  const toggle = (key: SortKey) =>
    setSort((s) =>
      s.key === key
        ? { key, dir: s.dir === "desc" ? "asc" : "desc" }
        : { key, dir: key === "name" ? "asc" : "desc" },
    );

  return (
    <div>
      <div className="mb-3 flex flex-col gap-3 sm:flex-row sm:items-center">
        <Input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter, e.g. G187, simple"
          className="h-9 max-w-96 rounded-md"
        />
        <Select value={kind} onValueChange={(v) => setKind(v as AgentKind | "all")}>
          <SelectTrigger className="h-9 w-fit gap-2 border-0 bg-neutral-100 text-sm shadow-none">
            <span className="text-neutral-500">Family:</span>
            <span className="font-medium">{KINDS.find((k) => k.id === kind)?.label}</span>
          </SelectTrigger>
          <SelectContent>
            {KINDS.map((k) => (
              <SelectItem key={k.id} value={k.id}>
                {k.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="overflow-x-auto rounded-sm border">
        <Table className="min-w-[1100px]">
          <TableHeader className="bg-neutral-50">
            <TableRow className="hover:bg-transparent">
              <TableHead rowSpan={2} className="border-r align-bottom">
                <button
                  type="button"
                  onClick={() => toggle("name")}
                  className="flex items-center gap-1.5 py-2 text-xs font-medium text-foreground"
                >
                  Agent
                  <SortIcon active={sort.key === "name"} dir={sort.dir} />
                </button>
              </TableHead>
              {groups.map((g) => (
                <TableHead
                  key={g.name}
                  colSpan={g.span}
                  className="h-8 border-r pt-3 text-xs font-medium text-foreground"
                >
                  {g.name}
                </TableHead>
              ))}
              <TableHead rowSpan={2} className="align-bottom text-xs font-medium text-foreground">
                Further analysis
              </TableHead>
            </TableRow>
            <TableRow className="hover:bg-transparent">
              {columns.map((c, i) => (
                <TableHead
                  key={c.key}
                  className={cn(
                    "h-auto pb-2 text-center",
                    columns[i + 1]?.group !== c.group && "border-r",
                  )}
                >
                  <button
                    type="button"
                    onClick={() => toggle(c.key)}
                    className="mx-auto flex items-center gap-1.5 text-xs font-medium text-foreground"
                  >
                    <span className="flex flex-col items-center leading-tight">
                      {c.label}
                      {c.unit ? (
                        <span className="text-[10px] font-normal text-neutral-500">{c.unit}</span>
                      ) : null}
                    </span>
                    <SortIcon active={sort.key === c.key} dir={sort.dir} />
                  </button>
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {shown.map((a) => (
              <TableRow key={a.spec} className="h-12">
                <TableCell className="border-r">
                  <div className="flex items-center gap-2">
                    <span
                      aria-hidden
                      className="h-5 w-1 shrink-0 rounded-[1px]"
                      style={{ background: agentColor(a.spec) }}
                    />
                    <AgentGlyph kind={a.kind} />
                    <Link
                      href={`/agents/${slug(a.spec)}`}
                      className="text-sm font-medium hover:underline"
                    >
                      {a.name}
                    </Link>
                    <span className="truncate text-sm text-neutral-500">{a.spec}</span>
                  </div>
                </TableCell>
                {columns.map((c, i) => {
                  const hint = c.hint?.(a);
                  const text = a.games || OPTIONAL.has(c.key) ? c.cell(a) : "n/a";
                  return (
                    <TableCell
                      key={c.key}
                      className={cn(
                        "text-center text-sm tabular-nums",
                        columns[i + 1]?.group !== c.group && "border-r",
                      )}
                    >
                      {hint ? (
                        <Tooltip>
                          <TooltipTrigger className="cursor-default">{text}</TooltipTrigger>
                          <TooltipContent>{hint}</TooltipContent>
                        </Tooltip>
                      ) : (
                        text
                      )}
                    </TableCell>
                  );
                })}
                <TableCell>
                  <div className="flex items-center gap-2 text-sm">
                    <Link
                      href={`/agents/${slug(a.spec)}`}
                      className="inline-flex items-center gap-1 hover:underline"
                    >
                      Agent <ArrowUpRight className="size-3.5" />
                    </Link>
                    <span className="h-4 w-px bg-border" />
                    <Link
                      href={`/arena?a=${encodeURIComponent(a.spec)}`}
                      className="inline-flex items-center gap-1 hover:underline"
                    >
                      Watch <ArrowUpRight className="size-3.5" />
                    </Link>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

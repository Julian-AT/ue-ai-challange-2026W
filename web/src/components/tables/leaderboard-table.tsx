"use client";

import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { agentColor } from "@/lib/colors";
import { slug } from "@/lib/data";
import { num, pct } from "@/lib/format";
import type { AgentRow } from "@/types/data";

type Key = "rating" | "win" | "loss" | "draw" | "items" | "medianP99MoveMs" | "maxMoveMs" | "games";

const COLUMNS: { key: Key; group: string; label: string; unit?: string; lowerBetter?: boolean }[] =
  [
    { key: "rating", group: "Strength", label: "Arena rating", unit: "95% interval" },
    { key: "win", group: "Results", label: "Won" },
    { key: "loss", group: "Results", label: "Lost", lowerBetter: true },
    { key: "draw", group: "Results", label: "Drawn" },
    { key: "items", group: "Items", label: "Items", unit: "per game" },
    { key: "medianP99MoveMs", group: "Speed", label: "p99 move", unit: "ms", lowerBetter: true },
    { key: "maxMoveMs", group: "Speed", label: "Worst move", unit: "ms", lowerBetter: true },
    { key: "games", group: "Data", label: "Games" },
  ];

const KIND: Record<string, string> = {
  ours: "Group 187",
  course: "Course",
  baseline: "Baseline",
  external: "External",
};

function cell(a: AgentRow, key: Key): string {
  switch (key) {
    case "rating":
      return num(a.rating);
    case "win":
    case "loss":
    case "draw":
      return pct(a[key]);
    case "items":
      return num(a.items, 2);
    case "medianP99MoveMs":
    case "maxMoveMs":
      return num(a[key], 1);
    case "games":
      return String(a.games);
  }
}

export function LeaderboardTable({ rows }: { rows: AgentRow[] }) {
  const [sort, setSort] = useState<{ key: Key; desc: boolean }>({ key: "rating", desc: true });
  const [filter, setFilter] = useState("");
  const shown = useMemo(() => {
    const needle = filter.trim().toLowerCase();
    return rows
      .filter((r) => !needle || `${r.name} ${r.kind} ${r.spec}`.toLowerCase().includes(needle))
      .sort((a, b) => {
        const d = (a[sort.key] ?? -1e9) - (b[sort.key] ?? -1e9);
        return sort.desc ? -d : d;
      });
  }, [rows, sort, filter]);

  return (
    <div>
      <input
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
        placeholder="Filter, e.g. G187, course"
        className="mb-4 h-9 w-full max-w-[384px] rounded-md border border-input bg-background px-3 text-[15px] outline-none placeholder:text-muted-foreground focus:border-foreground/40"
      />
      <div className="overflow-x-auto rounded-sm border border-border">
        <table className="w-full min-w-[980px] border-collapse text-[14px]">
          <thead className="bg-surface">
            <tr className="border-b border-border">
              <th className="px-3 pt-3 pb-1 text-left text-[12px] font-semibold" />
              {COLUMNS.map((c) => (
                <th
                  key={c.key}
                  className="border-l border-border px-3 pt-3 pb-1 text-[12px] font-semibold"
                >
                  {c.group}
                </th>
              ))}
            </tr>
            <tr className="border-b border-border">
              <th className="px-3 pb-3 text-left text-[12px] font-semibold">Agent</th>
              {COLUMNS.map((c) => {
                const active = sort.key === c.key;
                const Icon = active ? (sort.desc ? ArrowDown : ArrowUp) : ArrowUpDown;
                return (
                  <th
                    key={c.key}
                    className="border-l border-border px-3 pb-3 text-[12px] font-semibold"
                  >
                    <button
                      type="button"
                      className="mx-auto flex items-center gap-1"
                      onClick={() =>
                        setSort({ key: c.key, desc: active ? !sort.desc : !c.lowerBetter })
                      }
                    >
                      <span>
                        {c.label}
                        {c.unit ? (
                          <span className="block text-[11px] font-normal text-muted-foreground">
                            {c.unit}
                          </span>
                        ) : null}
                      </span>
                      <Icon className="size-3.5 text-muted-foreground" />
                    </button>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {shown.map((a) => (
              <tr key={a.spec} className="border-b border-border last:border-0 hover:bg-surface">
                <td className="px-3 py-3">
                  <Link href={`/agents/${slug(a.spec)}`} className="flex items-center gap-2.5">
                    <span
                      className="h-5 w-1 rounded-full"
                      style={{ background: agentColor(a.spec) }}
                    />
                    <span className="font-medium">{a.name}</span>
                    <span className="text-muted-foreground">{KIND[a.kind]}</span>
                  </Link>
                </td>
                {COLUMNS.map((c) => (
                  <td
                    key={c.key}
                    className="border-l border-border px-3 py-3 text-center tabular-nums"
                  >
                    {cell(a, c.key)}
                    {c.key === "rating" && a.ratingCi[0] !== null ? (
                      <span className="ml-1 text-[12px] text-muted-foreground">
                        {num(a.ratingCi[0])} to {num(a.ratingCi[1])}
                      </span>
                    ) : null}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

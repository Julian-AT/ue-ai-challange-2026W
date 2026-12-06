"use client";

import Link from "next/link";
import { AgentGlyph } from "@/components/site/agent-glyph";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { matrix, rated, slug } from "@/lib/data";
import { pct } from "@/lib/format";
import type { Summary } from "@/types/data";

function tone(net: number): string {
  const strength = Math.min(1, Math.abs(net));
  return net >= 0
    ? `color-mix(in oklab, var(--brand-green) ${8 + strength * 72}%, transparent)`
    : `color-mix(in oklab, var(--brand-orange) ${8 + strength * 72}%, transparent)`;
}

/** Row agent against column agent: share won / share lost, shaded by the net result. */
export function MatrixTable() {
  const order = rated();
  const index = new Map(matrix.agents.map((a, i) => [a, i]));
  const cell = (r: string, c: string): Summary | null => {
    const i = index.get(r);
    const j = index.get(c);
    return i === undefined || j === undefined ? null : (matrix.cells[i]?.[j] ?? null);
  };
  return (
    <div className="overflow-x-auto rounded-sm border">
      <table className="w-full min-w-[1100px] border-collapse text-xs">
        <thead>
          <tr className="bg-neutral-50">
            <th className="sticky left-0 z-10 border-r bg-neutral-50 px-3 py-3 text-left font-medium">
              Row vs. column
            </th>
            {order.map((c) => (
              <th key={c.spec} className="px-1 py-3 font-medium">
                <Link
                  href={`/agents/${slug(c.spec)}`}
                  className="flex flex-col items-center gap-1 hover:underline"
                >
                  <AgentGlyph kind={c.kind} />
                  {c.name}
                </Link>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {order.map((r) => (
            <tr key={r.spec} className="border-t">
              <th className="sticky left-0 z-10 border-r bg-background px-3 py-2 text-left font-medium whitespace-nowrap">
                <Link
                  href={`/agents/${slug(r.spec)}`}
                  className="flex items-center gap-2 hover:underline"
                >
                  <AgentGlyph kind={r.kind} />
                  {r.name}
                </Link>
              </th>
              {order.map((c) => {
                if (r.spec === c.spec) {
                  return (
                    <td key={c.spec} className="bg-neutral-50 text-center text-neutral-400">
                      –
                    </td>
                  );
                }
                const s = cell(r.spec, c.spec);
                if (!s || s.games === 0) {
                  return (
                    <td key={c.spec} className="p-0 text-center text-neutral-400">
                      <Tooltip>
                        <TooltipTrigger className="block h-full w-full cursor-default py-2.5">
                          –
                        </TooltipTrigger>
                        <TooltipContent className="text-xs">Not played yet</TooltipContent>
                      </Tooltip>
                    </td>
                  );
                }
                return (
                  <td key={c.spec} className="p-0" style={{ background: tone(s.win - s.loss) }}>
                    <Tooltip>
                      <TooltipTrigger className="block h-full w-full cursor-default px-1 py-2.5 text-center tabular-nums transition-shadow hover:shadow-[inset_0_0_0_1.5px_var(--foreground)]">
                        <span className="font-medium">{Math.round(s.win * 100)}</span>
                        <span className="text-neutral-600"> / {Math.round(s.loss * 100)}</span>
                      </TooltipTrigger>
                      <TooltipContent className="text-xs">
                        <p className="font-medium">
                          {r.name} vs. {c.name}
                        </p>
                        <p>
                          Won {pct(s.win)} · lost {pct(s.loss)} · drawn {pct(s.draw)}
                        </p>
                        <p>{s.games} games</p>
                      </TooltipContent>
                    </Tooltip>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

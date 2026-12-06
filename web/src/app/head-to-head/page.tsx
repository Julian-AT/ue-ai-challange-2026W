import type { Metadata } from "next";
import Link from "next/link";
import { SectionTitle } from "@/components/site/section";
import { agentName, matrix, rated, slug } from "@/lib/data";

export const metadata: Metadata = { title: "Head to head · G187 Arena" };

function tone(net: number): string {
  const strength = Math.min(1, Math.abs(net));
  const hue = net >= 0 ? 145 : 0;
  return `hsl(${hue} 65% 45% / ${0.08 + strength * 0.72})`;
}

export default function HeadToHeadPage() {
  const order = rated().map((a) => a.spec);
  const index = new Map(matrix.agents.map((a, i) => [a, i]));
  return (
    <div className="pt-10">
      <SectionTitle title="Head to head">
        Row agent against column agent, over the same seeds from both corners. Each cell shows wins
        and losses of the row agent; the rest are draws. Green means the row agent is ahead.
      </SectionTitle>
      <div className="overflow-x-auto rounded-lg border border-border">
        <table className="w-full min-w-[1100px] border-collapse text-[12.5px]">
          <thead>
            <tr className="bg-surface">
              <th className="sticky left-0 bg-surface px-3 py-3 text-left font-semibold">
                Row vs. column
              </th>
              {order.map((c) => (
                <th key={c} className="px-1 py-3 font-semibold">
                  <Link href={`/agents/${slug(c)}`} className="hover:underline">
                    {agentName(c)}
                  </Link>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {order.map((r) => (
              <tr key={r} className="border-t border-border">
                <th className="sticky left-0 bg-background px-3 py-2 text-left font-medium">
                  {agentName(r)}
                </th>
                {order.map((c) => {
                  const s = matrix.cells[index.get(r) ?? 0][index.get(c) ?? 0];
                  if (r === c || !s || s.games === 0) {
                    return <td key={c} className="bg-surface" />;
                  }
                  return (
                    <td
                      key={c}
                      className="px-1 py-2 text-center tabular-nums"
                      style={{ background: tone(s.win - s.loss) }}
                      title={`${agentName(r)} vs ${agentName(c)}: ${s.wins} won, ${s.losses} lost, ${s.draws} drawn of ${s.games}`}
                    >
                      <span className="font-semibold">{Math.round(s.win * 100)}</span>
                      <span className="text-foreground/60"> / {Math.round(s.loss * 100)}</span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-[13px] text-muted-foreground">
        Percent won / percent lost by the row agent. Hover a cell for counts.
      </p>
    </div>
  );
}

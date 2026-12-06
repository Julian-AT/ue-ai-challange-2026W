import Link from "next/link";
import { AgentGlyph } from "@/components/site/agent-glyph";
import { slug } from "@/lib/data";
import type { AgentRow } from "@/types/data";

/** White summary card on the grey page band, as on AA's leaderboard. */
export function HighlightCard({
  title,
  leaders,
  text,
}: {
  title: string;
  leaders: AgentRow[];
  text: string;
}) {
  return (
    <div className="flex flex-col gap-4 rounded-md bg-background p-4">
      <span className="w-fit rounded-full bg-brand-blue-light px-3 py-1.5 text-base">{title}</span>
      <p className="text-base leading-relaxed">
        {leaders.map((a, i) => (
          <span key={a.spec}>
            {i > 0 ? (i === leaders.length - 1 ? " and " : ", ") : null}
            <Link href={`/agents/${slug(a.spec)}`} className="hover:underline">
              {a.name}
            </Link>
          </span>
        ))}{" "}
        {text}
      </p>
      <div className="mt-auto flex gap-2">
        {leaders.map((a) => (
          <AgentGlyph key={a.spec} kind={a.kind} className="size-4" />
        ))}
      </div>
    </div>
  );
}

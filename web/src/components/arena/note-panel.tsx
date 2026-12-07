import { ACTIONS, type Note } from "@/lib/board";
import { cn } from "@/lib/utils";

const TIER = [
  { label: "dies", className: "bg-destructive/80" },
  { label: "risky", className: "bg-brand-yellow" },
  { label: "safe", className: "bg-brand-green" },
];

function byDepth(note: Note, action: number): { tier: number; depth: number }[] {
  const tiers = note.tiers[action] ?? [];
  return tiers.map((tier, i) => ({ tier, depth: tiers.length - i }));
}

export function NotePanel({ note }: { note: Note }) {
  const rows = Object.keys(note.value)
    .map(Number)
    .sort((a, b) => a - b);
  return (
    <div className="mt-4 border-t border-neutral-100 pt-3">
      <p className="text-xs text-muted-foreground">
        Chose <span className="font-medium text-foreground">{ACTIONS[note.action]}</span> · depth{" "}
        {note.depth}
        {note.contact ? " · in contact" : " · farming"}
        {note.hunting ? " · hunting" : ""} · {note.ms.toFixed(0)} ms
      </p>
      <table className="mt-2 w-full text-xs">
        <thead>
          <tr className="text-left text-muted-foreground">
            <th className="py-1 font-normal">Action</th>
            <th className="py-1 font-normal" title="Worst-case survivability, deepest search first">
              Safety by depth
            </th>
            <th className="py-1 text-right font-normal">Value</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((a) => (
            <tr key={a} className={cn(a === note.action && "font-semibold")}>
              <td className="py-0.5">
                {ACTIONS[a]}
                {note.kill[a] ? (
                  <span className="ml-1 text-brand-purple-dark dark:text-brand-purple-light">
                    kill
                  </span>
                ) : null}
              </td>
              <td className="py-0.5">
                <span className="flex gap-0.5">
                  {byDepth(note, a).map(({ tier, depth }) => (
                    <span
                      key={depth}
                      title={`depth ${depth}: ${TIER[tier]?.label}`}
                      className={cn("h-2.5 w-4 rounded-sm", TIER[tier]?.className)}
                    />
                  ))}
                </span>
              </td>
              <td className="py-0.5 text-right tabular-nums">{note.value[a]?.toFixed(3)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-[11px] text-muted-foreground">
        Safety: green safe, yellow risky, red dies, for the worst opponent reply. The agent picks
        the safest action, then the highest value.
      </p>
    </div>
  );
}

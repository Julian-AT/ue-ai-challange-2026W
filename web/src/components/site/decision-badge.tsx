import { cn } from "@/lib/utils";
import type { Experiment } from "@/types/data";

const STYLE: Record<Experiment["decision"], string> = {
  adopted: "bg-brand-mint text-brand-green-dark",
  rejected: "bg-[hsl(0_100%_95%)] text-[hsl(0_70%_38%)]",
  reference: "bg-neutral-100 text-neutral-700",
  running: "bg-brand-peach text-neutral-700",
  planned: "bg-neutral-100 text-neutral-500",
};

export function DecisionBadge({ decision }: { decision: Experiment["decision"] }) {
  return (
    <span
      className={cn(
        "inline-flex w-fit items-center rounded px-1.5 py-0.5 text-[11px] font-medium tracking-wide uppercase",
        STYLE[decision],
      )}
    >
      {decision}
    </span>
  );
}

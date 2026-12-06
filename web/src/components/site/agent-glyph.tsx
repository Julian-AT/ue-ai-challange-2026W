import type { SVGProps } from "react";
import { cn } from "@/lib/utils";
import type { AgentKind } from "@/types/data";

/** A small monochrome mark per agent family, drawn for this site. */
export function AgentGlyph({
  kind,
  className,
  ...props
}: { kind: AgentKind } & SVGProps<SVGSVGElement>) {
  const common = cn("size-3.5 shrink-0", className);
  if (kind === "ours") {
    return (
      <svg viewBox="0 0 16 16" className={common} aria-hidden {...props}>
        <rect x="1" y="1" width="6" height="6" rx="1" fill="currentColor" />
        <circle cx="12" cy="4" r="3" fill="currentColor" />
        <circle cx="4" cy="12" r="3" fill="currentColor" />
        <rect x="9" y="9" width="6" height="6" rx="1" fill="currentColor" />
      </svg>
    );
  }
  if (kind === "course") {
    return (
      <svg viewBox="0 0 16 16" className={common} aria-hidden {...props}>
        <path d="M8 1 15 5 8 9 1 5Z" fill="currentColor" />
        <path d="M4 7.5v3.5c0 1.4 1.8 2.5 4 2.5s4-1.1 4-2.5V7.5L8 10Z" fill="currentColor" />
      </svg>
    );
  }
  if (kind === "external") {
    return (
      <svg viewBox="0 0 16 16" className={common} aria-hidden {...props}>
        <path d="M8 1 10 6h5l-4 3 1.5 5L8 11l-4.5 3L5 9 1 6h5Z" fill="currentColor" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 16 16" className={common} aria-hidden {...props}>
      <circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" strokeWidth="2" />
      <circle cx="8" cy="8" r="2" fill="currentColor" />
    </svg>
  );
}

import { ArrowUpRight } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

export function SectionTitle({
  id,
  title,
  color = "var(--foreground)",
  children,
  link,
}: {
  id?: string;
  title: string;
  color?: string;
  children?: ReactNode;
  link?: { href: string; label: string };
}) {
  return (
    <div id={id} className="mb-8 flex scroll-mt-28 items-start justify-between gap-6">
      <div className="max-w-[640px]">
        <h2 className="flex items-center gap-3 text-[32px] leading-tight">
          <span aria-hidden className="size-5 shrink-0" style={{ background: color }} />
          {title}
        </h2>
        {children ? <div className="mt-3 text-[16px] leading-relaxed">{children}</div> : null}
      </div>
      {link ? (
        <Link href={link.href} className="flex shrink-0 items-center gap-3 text-[15px] font-medium">
          {link.label}
          <span className="flex size-8 items-center justify-center bg-foreground text-background">
            <ArrowUpRight className="size-4" />
          </span>
        </Link>
      ) : null}
    </div>
  );
}

export function ChartCard({
  title,
  subtitle,
  children,
  tabs,
  aside,
  href,
}: {
  title: string;
  subtitle?: ReactNode;
  children: ReactNode;
  tabs?: ReactNode;
  aside?: ReactNode;
  href?: string;
}) {
  return (
    <section className="overflow-hidden rounded-lg border border-border bg-card">
      {tabs ? <div className="border-b border-border bg-surface px-4 py-3">{tabs}</div> : null}
      <div className="p-4 sm:p-5">
        <div className="mb-4 flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-[560px]">
            <h3 className="flex items-center gap-2 text-[22px] leading-snug">
              {href ? (
                <Link href={href} className="flex items-center gap-1.5 hover:underline">
                  {title}
                  <ArrowUpRight className="size-3.5 text-muted-foreground" />
                </Link>
              ) : (
                title
              )}
            </h3>
            {subtitle ? (
              <p className="mt-1.5 text-[12.5px] leading-snug text-muted-foreground">{subtitle}</p>
            ) : null}
          </div>
          {aside}
        </div>
        {children}
      </div>
    </section>
  );
}

export function Pill({ children, active = false }: { children: ReactNode; active?: boolean }) {
  return (
    <span
      className={
        active
          ? "rounded-md bg-pill px-3 py-1.5 text-[14px] font-medium"
          : "px-3 py-1.5 text-[14px] text-foreground/80"
      }
    >
      {children}
    </span>
  );
}

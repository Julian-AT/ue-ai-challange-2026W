import { ArrowUpRight } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

/** Section heading as on artificialanalysis.ai: square, serif title, optional explore link. */
export function SectionHeader({
  id,
  title,
  color = "var(--foreground)",
  description,
  link,
}: {
  id?: string;
  title: string;
  color?: string;
  description?: ReactNode;
  link?: { href: string; label: string };
}) {
  return (
    <div id={id} className="mb-8 flex scroll-mt-36 flex-col gap-4">
      <div className="flex items-start justify-between gap-4">
        <h2 className="flex items-baseline gap-3">
          <span aria-hidden className="size-5 shrink-0" style={{ background: color }} />
          {link ? (
            <Link href={link.href} className="underline-offset-8 hover:underline">
              {title}
            </Link>
          ) : (
            title
          )}
        </h2>
        {link ? (
          <Link
            href={link.href}
            className="group flex shrink-0 items-center gap-2.5 text-sm font-medium"
          >
            {link.label}
            <span className="flex size-8 items-center justify-center bg-foreground text-background transition-colors group-hover:bg-brand-purple">
              <ArrowUpRight className="size-4" />
            </span>
          </Link>
        ) : null}
      </div>
      {description ? <p className="max-w-[60ch] text-base">{description}</p> : null}
    </div>
  );
}

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="container pt-9 pb-10">
      <h1 className="text-5xl leading-none md:text-6xl">{title}</h1>
      {children ? <p className="mt-4 max-w-[60ch] md:text-lg">{children}</p> : null}
    </div>
  );
}

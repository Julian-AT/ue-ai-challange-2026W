import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t border-border">
      <div className="mx-auto grid max-w-[1440px] gap-6 px-5 py-10 text-[14px] text-muted-foreground sm:grid-cols-[1fr_auto]">
        <p className="max-w-[720px]">
          Group 187, JKU AI challenge WS 2026. Every number on this site is generated from recorded
          arena games by <code className="font-mono text-[12.5px]">arena/export.py</code>. Most of
          the agent, the arena and this site were built with AI assistance; see{" "}
          <Link href="/about" className="underline">
            About
          </Link>
          .
        </p>
        <p>Layout inspired by artificialanalysis.ai; not affiliated.</p>
      </div>
    </footer>
  );
}

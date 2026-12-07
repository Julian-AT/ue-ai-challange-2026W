import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t">
      <div className="container flex flex-col gap-2 py-8 text-xs text-neutral-500 sm:flex-row sm:justify-between">
        <p>
          Group 187 · JKU AI challenge 2026 · Built mostly by AI,{" "}
          <Link href="/about" className="underline underline-offset-2 hover:text-foreground">
            see About
          </Link>
        </p>
        <p>
          Student project, not an official JKU site. Design after artificialanalysis.ai; not
          affiliated.
        </p>
      </div>
    </footer>
  );
}

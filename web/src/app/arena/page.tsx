import type { Metadata } from "next";
import { Suspense } from "react";
import { ArenaClient } from "@/components/arena/arena-client";
import { SectionTitle } from "@/components/site/section";

export const metadata: Metadata = { title: "Arena · G187 Arena" };

export default function ArenaPage() {
  return (
    <div className="pt-10">
      <SectionTitle title="Arena" color="var(--brand-plum)">
        Watch any two agents play. Live games run the same Python code as our arena inside your
        browser (Pyodide); recorded games replay the round robin move for move.
      </SectionTitle>
      <Suspense>
        <ArenaClient />
      </Suspense>
    </div>
  );
}

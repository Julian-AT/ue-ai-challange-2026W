import type { Metadata } from "next";
import { Suspense } from "react";
import { ArenaClient } from "@/components/arena/arena-client";
import { PageTitle } from "@/components/site/section";
import { pageMetadata } from "@/lib/site";

export const metadata: Metadata = pageMetadata(
  "Arena",
  "Watch any two Pommerman agents play live in your browser, with the same Python code as the benchmark, or replay recorded games move by move.",
  "/arena",
);

export default function ArenaPage() {
  return (
    <>
      <PageTitle title="Arena">
        Any two agents, live in your browser or replayed move for move
      </PageTitle>
      <div className="container">
        <Suspense>
          <ArenaClient />
        </Suspense>
      </div>
    </>
  );
}

import type { Metadata } from "next";
import { Suspense } from "react";
import { ArenaClient } from "@/components/arena/arena-client";
import { PageTitle } from "@/components/site/section";

export const metadata: Metadata = { title: "Arena · G187 Arena" };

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

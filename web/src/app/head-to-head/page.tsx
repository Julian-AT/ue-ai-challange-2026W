import type { Metadata } from "next";
import { MatrixTable } from "@/components/leaderboard/matrix-table";
import { PageTitle } from "@/components/site/section";
import { pageMetadata } from "@/lib/site";

export const metadata: Metadata = pageMetadata(
  "Head to head",
  "Percent won and lost for every pair of Pommerman agents in a 14,400-game round robin, from both corners on the same seeds.",
  "/head-to-head",
);

export default function HeadToHeadPage() {
  return (
    <>
      <PageTitle title="Head to head">Percent won / percent lost by the row agent</PageTitle>
      <div className="container">
        <MatrixTable />
      </div>
    </>
  );
}

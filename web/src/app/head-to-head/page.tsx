import type { Metadata } from "next";
import { MatrixTable } from "@/components/leaderboard/matrix-table";
import { PageTitle } from "@/components/site/section";

export const metadata: Metadata = { title: "Head to head · G187 Arena" };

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

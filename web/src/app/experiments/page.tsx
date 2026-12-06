import type { Metadata } from "next";
import { ExperimentCard } from "@/components/experiments/experiment-card";
import { PageTitle } from "@/components/site/section";
import { SideNav } from "@/components/site/side-nav";
import { agents, experiments } from "@/lib/data";

export const metadata: Metadata = { title: "Experiments · G187 Arena" };

const DOT = {
  adopted: "var(--brand-green)",
  rejected: "var(--brand-orange)",
  reference: "var(--neutral-500)",
  running: "var(--brand-yellow)",
  planned: "var(--neutral-400)",
};

const PLAYABLE = new Set(agents.filter((a) => a.kind !== "external").map((a) => a.spec));

function watchLink(specs: string[]): string | undefined {
  const spec = specs.find((s) => PLAYABLE.has(s));
  return spec ? `/arena?a=${encodeURIComponent(spec)}` : undefined;
}

export default function ExperimentsPage() {
  return (
    <>
      <PageTitle title="Experiments">
        Every design decision and the games behind it, newest last
      </PageTitle>
      <div className="container grid grid-cols-12 gap-x-7">
        <aside className="hidden lg:col-span-3 lg:block xl:col-span-2">
          <SideNav
            items={experiments.map((e) => ({ id: e.id, label: e.title, color: DOT[e.decision] }))}
          />
        </aside>
        <div className="col-span-full flex flex-col gap-20 lg:col-span-9 xl:col-span-10">
          {experiments.map((e) => (
            <ExperimentCard key={e.id} e={e} watch={watchLink(e.variants.map((v) => v.spec))} />
          ))}
        </div>
      </div>
    </>
  );
}

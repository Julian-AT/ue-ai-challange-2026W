import { ArrowUpRight, Play } from "lucide-react";
import Link from "next/link";
import { agents, experiments } from "@/lib/data";
import { num, pct } from "@/lib/format";

const CORNER =
  "absolute top-5 right-5 size-5 opacity-0 transition-opacity duration-200 group-hover:opacity-100 lg:top-[22px] lg:right-[22px]";
const TITLE = "font-serif text-4xl leading-none md:text-5xl lg:text-4xl xl:text-3xl 2xl:text-4xl";

function Terraces() {
  return (
    <svg
      viewBox="0 0 300 380"
      preserveAspectRatio="none"
      className="pointer-events-none absolute inset-0 -z-10 h-full w-full"
      aria-hidden
    >
      {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => (
        <path
          key={i}
          d={`M0 ${380 - i * 46} C 80 ${350 - i * 52}, 170 ${400 - i * 50}, 300 ${330 - i * 48} L300 380 L0 380 Z`}
          fill="var(--brand-mint)"
          className="animate-terrace"
          style={{ opacity: 0.07 + i * 0.03, animationDelay: `${i * 0.4}s` }}
        />
      ))}
    </svg>
  );
}

export function HomeTiles() {
  const ours = agents.find((a) => a.spec === "snap:s7");
  const log = experiments
    .filter((e) => e.decision !== "reference")
    .slice()
    .reverse();
  return (
    <div className="container mb-16 grid grid-cols-12 gap-x-7 gap-y-2 lg:mb-24 lg:gap-y-4">
      <div className="col-span-12 grid grid-cols-1 gap-2 md:grid-cols-2 lg:grid-cols-3 lg:gap-4 xl:col-span-8 xl:h-96">
        <Link
          href="/agents/snap-s7"
          className="group relative flex flex-col items-start justify-center gap-6 rounded-xl bg-neutral-900 px-5 py-8 text-white ring-1 ring-white/10 ring-inset md:col-span-2 lg:col-span-1 lg:px-7 lg:py-10 dark:bg-[hsl(0_0%_12%)]"
        >
          <ArrowUpRight className={CORNER} />
          <p className={TITLE}>G187 S7</p>
          <div className="flex flex-col gap-3 font-mono text-sm">
            <p className="text-neutral-400">
              # <span className="text-brand-yellow">ROUND 1:</span> safe joint search
            </p>
            <p className="text-neutral-400">
              rating {num(ours?.rating)} · lost {pct(ours?.loss ?? 0)}
            </p>
            <p className="text-brand-yellow">
              <span className="text-brand-orange">make</span> submission
              <span className="ml-1 inline-block h-[1.15em] w-[0.6em] translate-y-[0.2em] animate-blink bg-neutral-600" />
            </p>
          </div>
        </Link>
        <Link
          href="/arena"
          className="group relative isolate flex flex-col items-center justify-center gap-4 overflow-hidden rounded-xl bg-brand-green-dark px-5 py-8 text-center text-white lg:px-7 lg:py-10"
        >
          <Terraces />
          <ArrowUpRight className={CORNER} />
          <p className="max-w-[16ch] text-base leading-tight text-balance">
            <span className="opacity-50">Watch any two agents</span> play live
          </p>
          <p className={`flex items-center gap-[0.3em] ${TITLE}`}>
            <Play className="size-[0.55em] fill-current" />
            Arena
          </p>
        </Link>
        <Link
          href="/experiments"
          className="group relative isolate flex flex-col items-center justify-center gap-6 overflow-hidden rounded-xl bg-brand-blue px-5 py-8 text-center text-white lg:px-7 lg:py-10"
        >
          <span aria-hidden className="pointer-events-none absolute inset-0 -z-10">
            <span className="absolute top-[30.8%] left-[-118%] h-[158.4%] w-[216%] animate-mix-a bg-[radial-gradient(closest-side,var(--brand-plum)_0%,color-mix(in_oklab,var(--brand-plum)_72%,transparent)_47%,transparent_100%)]" />
            <span className="absolute top-[70%] left-[47%] h-[70%] w-[126%] animate-mix-b bg-[radial-gradient(closest-side,color-mix(in_oklab,var(--brand-purple)_90%,transparent)_0%,transparent_100%)]" />
            <span className="absolute inset-0 origin-top-right transition-transform duration-700 ease-out group-hover:scale-[1.15]">
              <span className="absolute top-[-67%] left-[20%] h-[118%] w-[167%] animate-mix-c bg-[radial-gradient(closest-side,color-mix(in_oklab,var(--brand-magenta)_95%,transparent)_0%,color-mix(in_oklab,var(--brand-purple-light)_60%,transparent)_40%,transparent_100%)]" />
            </span>
            <span className="absolute inset-0 rounded-xl shadow-[inset_0_1px_0_hsl(0_0%_100%/0.18),inset_0_0_0_1px_hsl(0_0%_100%/0.06)]" />
          </span>
          <ArrowUpRight className={CORNER} />
          <p className={`${TITLE} leading-tight text-balance`}>Why we chose</p>
          <p className="-mx-4 self-stretch text-base text-balance">
            Safety <span className="opacity-50">/</span> Search{" "}
            <span className="opacity-50">/</span> Tuning
          </p>
        </Link>
      </div>
      <div className="col-span-12 flex max-h-64 flex-col bg-brand-blue-light xl:col-span-4 xl:col-start-9 xl:max-h-96">
        <div className="flex shrink-0 items-center justify-between gap-3 p-4 md:p-5">
          <Link href="/experiments" className="min-w-0 flex-1 font-serif text-xl font-medium">
            Changelog
          </Link>
          <Link
            href="/experiments"
            aria-label="All experiments"
            className="flex size-8 shrink-0 items-center justify-center bg-black transition-colors hover:bg-brand-purple"
          >
            <ArrowUpRight className="size-4 text-white" />
          </Link>
        </div>
        <div className="grid min-h-0 auto-rows-max grid-cols-[auto_1fr] gap-x-3 overflow-y-auto px-5 pt-2">
          {log.map((e, i) => (
            <div key={e.id} className="contents">
              <div className="flex flex-col items-center">
                <div
                  className={`size-3 flex-none rounded-full ${e.decision === "adopted" ? "bg-brand-plum dark:bg-brand-purple" : "bg-neutral-400"}`}
                />
              </div>
              <div className="text-xs leading-none text-neutral-500 capitalize">
                {e.decision}
                {e.date ? ` · ${e.date}` : ""}
              </div>
              <div className="flex flex-col items-center">
                {i < log.length - 1 ? <div className="h-full w-px bg-neutral-500" /> : null}
              </div>
              <Link
                href={`/experiments#${e.id}`}
                className="mt-1.5 mb-6 line-clamp-2 text-sm leading-4 underline-offset-2 hover:underline"
              >
                {e.title}
              </Link>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

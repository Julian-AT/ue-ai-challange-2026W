"use client";

import { type ReactNode, useLayoutEffect, useRef, useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { cn } from "@/lib/utils";

export interface Tab {
  id: string;
  label: string;
  badge?: string;
  content: ReactNode;
}

interface Box {
  left: number;
  width: number;
  height: number;
  top: number;
}

/** A highlight that glides to the active tab, as on artificialanalysis.ai. */
function useIndicator(active: string) {
  const list = useRef<HTMLDivElement>(null);
  const [box, setBox] = useState<Box | null>(null);
  useLayoutEffect(() => {
    const measure = () => {
      const el = list.current?.querySelector<HTMLElement>(`[data-tab="${active}"]`);
      if (el) {
        setBox({
          left: el.offsetLeft,
          width: el.offsetWidth,
          height: el.offsetHeight,
          top: el.offsetTop,
        });
      }
    };
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [active]);
  return { list, box };
}

/** The tab strip of a chart card: grey header band, gliding box behind the active tab. */
export function CardTabs({ tabs, className }: { tabs: Tab[]; className?: string }) {
  const [active, setActive] = useState(tabs[0]?.id ?? "");
  const { list, box } = useIndicator(active);
  return (
    <Tabs
      value={active}
      onValueChange={setActive}
      className={cn("gap-0 rounded-lg border", className)}
    >
      {tabs.length > 1 ? (
        <div className="w-full overflow-x-auto rounded-t-lg border-b bg-neutral-50 px-1 py-3">
          <TabsList
            ref={list}
            className="relative h-auto min-w-full justify-start gap-0 rounded-none border-0 bg-transparent p-0 shadow-none"
          >
            {tabs.map((t) => (
              <TabsTrigger
                key={t.id}
                value={t.id}
                data-tab={t.id}
                className="z-10 h-auto flex-none rounded-none border-0 bg-transparent px-6 py-2 text-sm font-medium text-neutral-700 shadow-none data-[state=active]:bg-transparent data-[state=active]:text-foreground data-[state=active]:shadow-none dark:data-[state=active]:bg-transparent"
              >
                {t.label}
                {t.badge ? (
                  <span className="align-bottom text-xs text-brand-purple-dark dark:text-brand-purple-light">
                    {t.badge}
                  </span>
                ) : null}
              </TabsTrigger>
            ))}
            {box ? (
              <span
                aria-hidden
                className="pointer-events-none absolute rounded bg-neutral-100"
                style={{
                  ...box,
                  transition:
                    "left 280ms cubic-bezier(0.33,1,0.68,1), width 280ms cubic-bezier(0.33,1,0.68,1)",
                }}
              />
            ) : null}
          </TabsList>
        </div>
      ) : null}
      {tabs.map((t) => (
        <TabsContent key={t.id} value={t.id} className="mt-0 p-4">
          {t.content}
        </TabsContent>
      ))}
    </Tabs>
  );
}

/** The rounded segmented control above the home charts. */
export function Segmented({
  options,
  value,
  onChange,
  stretch,
}: {
  options: { id: string; label: string }[];
  value: string;
  onChange: (id: string) => void;
  stretch?: boolean;
}) {
  const { list, box } = useIndicator(value);
  return (
    <div
      ref={list}
      className={cn("relative rounded-full bg-neutral-100 p-1", stretch ? "flex" : "inline-flex")}
    >
      {options.map((o) => (
        <button
          key={o.id}
          type="button"
          data-tab={o.id}
          aria-pressed={o.id === value}
          onClick={() => onChange(o.id)}
          className={cn(
            "relative z-10 rounded-full px-3 py-2 text-sm whitespace-nowrap transition-colors sm:px-5",
            stretch && "flex-1",
            o.id === value
              ? "font-medium text-background"
              : "text-neutral-600 hover:text-foreground",
          )}
        >
          {o.label}
        </button>
      ))}
      {box ? (
        <span
          aria-hidden
          className="pointer-events-none absolute rounded-full bg-foreground"
          style={{
            ...box,
            transition:
              "left 280ms cubic-bezier(0.33,1,0.68,1), width 280ms cubic-bezier(0.33,1,0.68,1)",
          }}
        />
      ) : null}
    </div>
  );
}

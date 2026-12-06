"use client";

import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";

export interface SideNavItem {
  id: string;
  label: string;
  color: string;
}

/** Section list beside the content; the section in view gets its colour. */
export function SideNav({ items }: { items: SideNavItem[] }) {
  const [active, setActive] = useState(items[0]?.id);
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting);
        if (visible[0]) setActive(visible[0].target.id);
      },
      { rootMargin: "-140px 0px -60% 0px" },
    );
    for (const item of items) {
      const el = document.getElementById(item.id);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, [items]);
  return (
    <nav className="sticky top-36 flex flex-col gap-3">
      {items.map((item) => (
        <a key={item.id} href={`#${item.id}`} className="group flex gap-2">
          <span
            className="mt-1 size-2 shrink-0 transition-colors"
            style={{ background: active === item.id ? item.color : "var(--neutral-500)" }}
          />
          <span
            className={cn(
              "text-xs transition-opacity group-hover:opacity-100",
              active === item.id ? "opacity-100" : "opacity-50",
            )}
          >
            {item.label}
          </span>
        </a>
      ))}
    </nav>
  );
}

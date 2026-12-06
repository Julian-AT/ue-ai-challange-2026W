"use client";

import { Moon, Sun } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/leaderboard", label: "Leaderboard" },
  { href: "/head-to-head", label: "Head to head" },
  { href: "/experiments", label: "Experiments" },
  { href: "/arena", label: "Arena" },
  { href: "/agents/snap-s7", label: "Our agent" },
  { href: "/about", label: "About" },
];

function ThemeToggle() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const stored = localStorage.getItem("theme");
    const prefers = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const isDark = stored ? stored === "dark" : prefers;
    document.documentElement.classList.toggle("dark", isDark);
    setDark(isDark);
  }, []);
  function toggle() {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("theme", next ? "dark" : "light");
    setDark(next);
  }
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
      className="flex size-9 items-center justify-center rounded-md bg-pill text-foreground transition-colors hover:bg-input"
    >
      {dark ? <Sun className="size-4" /> : <Moon className="size-4" />}
    </button>
  );
}

export function SiteHeader() {
  const path = usePathname();
  return (
    <header className="sticky top-0 z-40 bg-background/90 backdrop-blur-md">
      <div className="mx-auto flex h-[84px] max-w-[1440px] items-center justify-between gap-4 px-5">
        <Link
          href="/"
          className="flex h-9 items-center gap-2 rounded-full bg-foreground px-3.5 text-background"
        >
          <span aria-hidden className="grid size-4 grid-cols-2 gap-[2px]">
            <span className="rounded-[1px] bg-background" />
            <span className="rounded-full bg-background" />
            <span className="rounded-full bg-background" />
            <span className="rounded-[1px] bg-background" />
          </span>
          <span className="font-serif text-[17px] leading-none">G187 Arena</span>
        </Link>
        <nav className="hidden items-center rounded-full bg-pill p-1 lg:flex">
          {NAV.map((item) => {
            const active = path === item.href || path.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "rounded-full px-3 py-1.5 text-[15px] text-foreground/85 transition-colors hover:text-foreground",
                  active && "bg-background text-foreground shadow-[0_1px_2px_#0000000f]",
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="flex items-center gap-1.5">
          <Link
            href="/arena"
            className="flex h-9 items-center rounded-md bg-brand-plum px-3 text-[15px] font-medium text-white"
          >
            Watch a game
          </Link>
          <ThemeToggle />
        </div>
      </div>
      <nav className="flex gap-1 overflow-x-auto px-5 pb-3 lg:hidden">
        {NAV.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="shrink-0 rounded-full bg-pill px-3 py-1.5 text-sm"
          >
            {item.label}
          </Link>
        ))}
      </nav>
    </header>
  );
}

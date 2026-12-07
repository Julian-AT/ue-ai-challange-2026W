"use client";

import { Menu, Moon, Sun } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { CommandSearch } from "@/components/site/command-search";
import { Drawer, DrawerContent, DrawerTitle, DrawerTrigger } from "@/components/ui/drawer";
import { NAV } from "@/lib/nav";
import { cn } from "@/lib/utils";

function Logo() {
  return (
    <Link
      href="/"
      className="flex shrink-0 items-center gap-2 self-stretch rounded-full bg-black px-3 select-none dark:ring-1 dark:ring-white/15"
    >
      <svg viewBox="0 0 16 16" className="size-4 text-white" aria-hidden>
        <rect x="1" y="1" width="6" height="6" rx="1" fill="currentColor" />
        <circle cx="12" cy="4" r="3" fill="currentColor" />
        <circle cx="4" cy="12" r="3" fill="currentColor" />
        <rect x="9" y="9" width="6" height="6" rx="1" fill="currentColor" />
      </svg>
      <span className="hidden font-serif whitespace-nowrap text-white sm:block">G187 Arena</span>
    </Link>
  );
}

function ThemeToggle() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const isDark = localStorage.getItem("theme") === "dark";
    document.documentElement.classList.toggle("dark", isDark);
    setDark(isDark);
  }, []);
  const toggle = () => {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("theme", next ? "dark" : "light");
    setDark(next);
  };
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={dark ? "Light mode" : "Dark mode"}
      className="inline-flex size-9 items-center justify-center rounded-lg bg-neutral-100 transition-colors hover:bg-neutral-200"
    >
      {dark ? <Sun className="size-4" /> : <Moon className="size-4" />}
    </button>
  );
}

/** The pill nav: a black highlight follows the pointer, as on artificialanalysis.ai. */
function PillNav() {
  const path = usePathname();
  const list = useRef<HTMLUListElement>(null);
  const [hl, setHl] = useState<{ left: number; width: number; on: boolean }>({
    left: 0,
    width: 0,
    on: false,
  });
  const [hovered, setHovered] = useState<string | null>(null);
  const moveTo = (el: HTMLElement, href: string) => {
    setHl({ left: el.offsetLeft, width: el.offsetWidth, on: true });
    setHovered(href);
  };
  return (
    <ul
      ref={list}
      onMouseLeave={() => {
        setHl((h) => ({ ...h, on: false }));
        setHovered(null);
      }}
      className="relative flex items-center rounded-[1.5rem] bg-neutral-100 [clip-path:inset(0_round_1.5rem)]"
    >
      {NAV.map((n) => {
        const active = path.startsWith(n.href);
        const lit = hovered === n.href;
        return (
          <li key={n.href} className="z-10">
            <Link
              href={n.href}
              onMouseEnter={(e) => moveTo(e.currentTarget, n.href)}
              onFocus={(e) => moveTo(e.currentTarget, n.href)}
              className={cn(
                "inline-flex items-center rounded-3xl px-3 py-2 text-sm whitespace-nowrap transition-colors",
                lit ? "text-white" : active ? "font-medium text-foreground" : "text-foreground",
              )}
            >
              {n.label}
            </Link>
          </li>
        );
      })}
      <span
        aria-hidden
        className="pointer-events-none absolute top-0 bottom-0 rounded-3xl bg-black"
        style={{
          left: hl.left,
          width: hl.width,
          opacity: hl.on ? 1 : 0,
          transition: hl.on
            ? "left 180ms ease-out, width 180ms ease-out, opacity 120ms ease-out"
            : "opacity 120ms ease-out",
        }}
      />
    </ul>
  );
}

function MobileMenu() {
  const [open, setOpen] = useState(false);
  return (
    <Drawer open={open} onOpenChange={setOpen}>
      <DrawerTrigger asChild>
        <button
          type="button"
          aria-label="Menu"
          className="inline-flex size-9 items-center justify-center rounded-lg bg-neutral-100"
        >
          <Menu className="size-4" />
        </button>
      </DrawerTrigger>
      <DrawerContent>
        <DrawerTitle className="sr-only">Menu</DrawerTitle>
        <nav className="flex flex-col p-4">
          {NAV.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              onClick={() => setOpen(false)}
              className="border-b py-3 text-lg last:border-0"
            >
              {n.label}
            </Link>
          ))}
        </nav>
      </DrawerContent>
    </Drawer>
  );
}

export function SiteHeader() {
  return (
    <header className="fixed inset-x-0 top-6 z-50">
      <div className="container flex h-9 items-stretch justify-between gap-2">
        <Logo />
        <nav aria-label="Main" className="hidden xl:block">
          <PillNav />
        </nav>
        <div className="flex items-center gap-1">
          <Link
            href="/arena"
            className="inline-flex h-9 items-center rounded-lg bg-brand-purple-dark px-3 text-sm text-white shadow-sm transition-colors hover:bg-brand-purple-dark/90"
          >
            Watch a game
          </Link>
          <CommandSearch />
          <ThemeToggle />
          <div className="xl:hidden">
            <MobileMenu />
          </div>
        </div>
      </div>
    </header>
  );
}

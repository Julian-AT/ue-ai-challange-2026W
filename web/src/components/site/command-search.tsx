"use client";

import { Command as CommandIcon, FileText, FlaskConical, Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AgentGlyph } from "@/components/site/agent-glyph";
import {
  Command,
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandShortcut,
} from "@/components/ui/command";
import { agents, experiments, slug } from "@/lib/data";
import { num } from "@/lib/format";
import { PAGES } from "@/lib/nav";

/** Search button and the ⌘K palette over agents, experiments and pages. */
export function CommandSearch() {
  const [open, setOpen] = useState(false);
  const router = useRouter();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() === "k" && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        setOpen((o) => !o);
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  const go = (href: string) => {
    setOpen(false);
    router.push(href);
  };

  return (
    <>
      <button
        type="button"
        aria-label="Search"
        onClick={() => setOpen(true)}
        className="inline-flex h-9 items-center gap-2 rounded-lg bg-neutral-100 px-2.5 text-sm transition-colors hover:bg-neutral-200"
      >
        <Search className="size-4" />
        <span className="hidden items-center gap-0.5 text-neutral-700 2xl:inline-flex">
          <CommandIcon className="size-3" />K
        </span>
      </button>
      <CommandDialog
        open={open}
        onOpenChange={setOpen}
        title="Search"
        description="Search agents, experiments and pages"
      >
        <Command>
          <CommandInput placeholder="Search agents, experiments, pages…" />
          <CommandList>
            <CommandEmpty>No results.</CommandEmpty>
            <CommandGroup heading="Agents">
              {agents.map((a) => (
                <CommandItem
                  key={a.spec}
                  value={`${a.name} ${a.spec}`}
                  onSelect={() => go(`/agents/${slug(a.spec)}`)}
                >
                  <AgentGlyph kind={a.kind} />
                  {a.name}
                  <CommandShortcut>{a.rating !== null ? num(a.rating) : ""}</CommandShortcut>
                </CommandItem>
              ))}
            </CommandGroup>
            <CommandGroup heading="Experiments">
              {experiments.map((e) => (
                <CommandItem
                  key={e.id}
                  value={`${e.title} ${e.id}`}
                  onSelect={() => go(`/experiments#${e.id}`)}
                >
                  <FlaskConical />
                  {e.title}
                  <CommandShortcut className="capitalize">{e.decision}</CommandShortcut>
                </CommandItem>
              ))}
            </CommandGroup>
            <CommandGroup heading="Pages">
              {PAGES.map((p) => (
                <CommandItem key={p.href} value={p.label} onSelect={() => go(p.href)}>
                  <FileText />
                  {p.label}
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </CommandDialog>
    </>
  );
}

"use client";

import {
  ArrowUpRight,
  Check,
  ChevronsUpDown,
  ImageDown,
  Link2,
  Maximize2,
  Table as TableIcon,
} from "lucide-react";
import Link from "next/link";
import { type ReactNode, useId, useRef, useState } from "react";
import { AgentGlyph } from "@/components/site/agent-glyph";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { downloadSvgAsPng } from "@/lib/download";
import { cn } from "@/lib/utils";
import type { AgentRow } from "@/types/data";

export interface DataTable {
  columns: string[];
  rows: { key: string; cells: (string | number)[] }[];
}

const TOOL =
  "inline-flex size-8 items-center justify-center rounded-lg border border-neutral-100 bg-background text-foreground transition-colors hover:bg-neutral-50 [&_svg]:size-4";

function Tool({
  label,
  onClick,
  active,
  children,
}: {
  label: string;
  onClick: () => void;
  active?: boolean;
  children: ReactNode;
}) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button
          type="button"
          aria-label={label}
          onClick={onClick}
          className={cn(TOOL, active && "border-foreground")}
        >
          {children}
        </button>
      </TooltipTrigger>
      <TooltipContent>{label}</TooltipContent>
    </Tooltip>
  );
}

function AgentPicker({
  agents,
  selected,
  onChange,
}: {
  agents: AgentRow[];
  selected: Set<string>;
  onChange: (next: Set<string>) => void;
}) {
  const toggle = (spec: string) => {
    const next = new Set(selected);
    if (next.has(spec)) next.delete(spec);
    else next.add(spec);
    if (next.size > 0) onChange(next);
  };
  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          type="button"
          className="inline-flex h-8 w-full items-center justify-between gap-2 rounded-lg border border-neutral-100 bg-brand-blue-light px-3 text-sm transition-colors hover:border-neutral-700"
        >
          <span className="truncate">
            {selected.size} of {agents.length} agents
          </span>
          <ChevronsUpDown className="size-4" />
        </button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-72 p-0">
        <Command>
          <CommandInput placeholder="Search agents" />
          <CommandList>
            <CommandEmpty>No agent found.</CommandEmpty>
            <CommandGroup>
              <CommandItem onSelect={() => onChange(new Set(agents.map((a) => a.spec)))}>
                Select all
              </CommandItem>
              {agents.map((a) => (
                <CommandItem key={a.spec} value={a.name} onSelect={() => toggle(a.spec)}>
                  <Checkbox checked={selected.has(a.spec)} className="pointer-events-none" />
                  <AgentGlyph kind={a.kind} className="text-muted-foreground" />
                  {a.name}
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}

function DataTableView({ table }: { table: DataTable }) {
  return (
    <div className="max-h-[420px] overflow-auto rounded-md border">
      <Table>
        <TableHeader className="sticky top-0 bg-neutral-50">
          <TableRow>
            {table.columns.map((c) => (
              <TableHead key={c} className="text-xs">
                {c}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {table.rows.map((r) => (
            <TableRow key={r.key}>
              {r.cells.map((c, i) => (
                <TableCell key={table.columns[i]} className="text-sm tabular-nums">
                  {c}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

/**
 * One chart with the artificialanalysis.ai card header: serif title, one-line subtitle,
 * toolbar (link, PNG, table, fullscreen) and an agent picker that filters the chart.
 */
export function ChartPanel({
  id,
  title,
  href,
  subtitle,
  agents,
  initial,
  height = 320,
  table,
  children,
}: {
  id?: string;
  title: string;
  href?: string;
  subtitle: string;
  agents?: AgentRow[];
  initial?: string[];
  height?: number;
  table: (selected: Set<string>) => DataTable;
  children: (selected: Set<string>, height: number) => ReactNode;
}) {
  const auto = useId();
  const anchor = id ?? auto.replace(/:/g, "");
  const [selected, setSelected] = useState<Set<string>>(
    () => new Set(initial ?? agents?.map((a) => a.spec) ?? []),
  );
  const [showTable, setShowTable] = useState(false);
  const [full, setFull] = useState(false);
  const [copied, setCopied] = useState(false);
  const body = useRef<HTMLDivElement>(null);

  const copyLink = () => {
    const url = `${window.location.origin}${window.location.pathname}#${anchor}`;
    void navigator.clipboard.writeText(url).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  };
  const download = () => {
    const svg = body.current?.querySelector<SVGSVGElement>("svg.recharts-surface");
    if (svg) void downloadSvgAsPng(svg, `${anchor}.png`);
  };

  return (
    <div id={anchor} className="scroll-mt-36">
      <div className="mb-5 grid grid-cols-12 gap-6 xl:gap-12">
        <div className="col-span-12 flex min-w-0 flex-col gap-1 sm:col-span-7 xl:col-span-8">
          <h3 className="text-xl">
            {href ? (
              <Link
                href={href}
                className="group/title decoration-1 underline-offset-4 hover:underline"
              >
                {title}
                <ArrowUpRight className="mt-1 ml-1 inline-block size-4 align-top text-neutral-500 group-hover/title:text-foreground" />
              </Link>
            ) : (
              title
            )}
          </h3>
          <p className="max-w-[60ch] text-xs text-neutral-500">{subtitle}</p>
        </div>
        <div className="col-span-12 flex flex-col gap-2 sm:col-span-5 xl:col-span-4">
          <div className="flex items-center justify-end gap-1">
            <Tool label={copied ? "Copied" : "Copy link"} onClick={copyLink}>
              {copied ? <Check /> : <Link2 />}
            </Tool>
            <Tool label="Download PNG" onClick={download}>
              <ImageDown />
            </Tool>
            <Tool
              label={showTable ? "Show chart" : "Show table"}
              onClick={() => setShowTable(!showTable)}
              active={showTable}
            >
              <TableIcon />
            </Tool>
            <Tool label="Full screen" onClick={() => setFull(true)}>
              <Maximize2 />
            </Tool>
          </div>
          {agents && agents.length > 1 ? (
            <AgentPicker agents={agents} selected={selected} onChange={setSelected} />
          ) : null}
        </div>
      </div>
      <div ref={body}>
        {showTable ? <DataTableView table={table(selected)} /> : children(selected, height)}
      </div>
      <Dialog open={full} onOpenChange={setFull}>
        <DialogContent className="w-[96vw] max-w-[96vw] sm:max-w-[96vw]">
          <DialogTitle className="font-serif text-xl font-normal">{title}</DialogTitle>
          <p className="-mt-2 text-xs text-neutral-500">{subtitle}</p>
          {children(selected, Math.round(height * 1.7))}
        </DialogContent>
      </Dialog>
    </div>
  );
}

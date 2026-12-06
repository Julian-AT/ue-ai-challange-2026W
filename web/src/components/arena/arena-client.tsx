"use client";

import { Pause, Play, SkipBack, SkipForward } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { BoardView } from "@/components/arena/board-view";
import { NotePanel } from "@/components/arena/note-panel";
import { useArenaWorker } from "@/components/arena/use-arena-worker";
import {
  delayMs,
  EMPTY,
  needsStep,
  outcome,
  playback,
  type RecordedGame,
  type ReplayIndexEntry,
  recordedOutcome,
  SPEEDS,
} from "@/lib/board";
import { agentColor } from "@/lib/colors";
import { agentName, agents } from "@/lib/data";
import { cn } from "@/lib/utils";

const LIVE_AGENTS = agents.filter((a) => a.kind !== "external").map((a) => a.spec);
// The S7 snapshot predates move notes; the current package plays identically at default weights.
const LIVE_SPEC: Record<string, string> = { "snap:s7": "group187" };
const BUDGETS = [
  { label: "Tournament CPU", timeScale: 3.4, hint: "Time budgets / 3.4, as in all arena games" },
  { label: "Full 500 ms", timeScale: 1, hint: "The real limit on your machine; slower" },
];

type Mode = "live" | "recorded";

function seatColors(specs: [string, string]): [string, string] {
  const first = agentColor(specs[0]);
  const second = agentColor(specs[1]);
  return [first, second === first ? "var(--brand-orange)" : second];
}

function Select({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <label className="block">
      <span className="text-[12.5px] font-medium text-muted-foreground">{label}</span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 h-9 w-full rounded-md border border-input bg-background px-2 text-[14px]"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}

export function ArenaClient() {
  const params = useSearchParams();
  const worker = useArenaWorker();
  const [mode, setMode] = useState<Mode>("live");
  const [specs, setSpecs] = useState<[string, string]>([
    LIVE_AGENTS.includes(params.get("a") ?? "") ? (params.get("a") as string) : "snap:s7",
    "simple",
  ]);
  const [seed, setSeed] = useState(1);
  const [budget, setBudget] = useState(BUDGETS[0].timeScale);
  const [speed, setSpeed] = useState(1);
  const [shown, setShown] = useState<[string, string]>(specs);
  const [state, dispatch] = useReducer(playback, EMPTY);
  const [index, setIndex] = useState<ReplayIndexEntry[]>([]);
  const [pairing, setPairing] = useState("");
  const [games, setGames] = useState<RecordedGame[]>([]);
  const [gameIndex, setGameIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const live = useRef({ game: 0, busy: false });

  useEffect(() => {
    fetch("/data/replays/index.json")
      .then((r) => (r.ok ? r.json() : []))
      .then((entries: ReplayIndexEntry[]) => {
        setIndex(entries);
        const ours =
          entries.find((e) => e.agents.includes("snap:s7") && e.agents.includes("simple")) ??
          entries[0];
        if (ours) setPairing(ours.key);
      })
      .catch(() => setIndex([]));
  }, []);

  useEffect(() => {
    if (!pairing) return;
    fetch(`/data/replays/${pairing}.json`)
      .then((r) => r.json())
      .then((loaded: RecordedGame[]) => {
        setGames(loaded);
        setGameIndex(0);
      });
  }, [pairing]);

  const startLive = useCallback(async () => {
    const id = ++live.current.game;
    live.current.busy = true;
    setError(null);
    dispatch({ type: "reset" });
    setShown(specs);
    try {
      const run = specs.map((s) => LIVE_SPEC[s] ?? s) as [string, string];
      const first = await worker.newGame(run, seed, budget);
      if (id !== live.current.game) return;
      dispatch({ type: "append", frame: first.frame, notes: first.notes, ms: first.ms });
      dispatch({ type: "play" });
    } catch (e) {
      setError(String(e));
    } finally {
      if (id === live.current.game) live.current.busy = false;
    }
  }, [specs, seed, budget, worker]);

  const startRecorded = useCallback(async () => {
    const game = games[gameIndex];
    if (!game) return;
    ++live.current.game;
    setError(null);
    dispatch({ type: "reset" });
    setShown(game.specs);
    try {
      const frames = await worker.replay({ board: game.board, items: game.items }, game.actions);
      dispatch({ type: "load", frames });
      dispatch({ type: "play" });
    } catch (e) {
      setError(String(e));
    }
  }, [games, gameIndex, worker]);

  useEffect(() => {
    if (!state.playing) return;
    const wait = delayMs(SPEEDS[speed].stepsPerSecond);
    if (state.index < state.frames.length - 1) {
      const timer = setTimeout(() => dispatch({ type: "advance" }), wait);
      return () => clearTimeout(timer);
    }
    if (!needsStep(state)) {
      if (state.frames.at(-1)?.done) dispatch({ type: "pause" });
      return;
    }
    if (live.current.busy) return;
    const id = live.current.game;
    const timer = setTimeout(async () => {
      live.current.busy = true;
      try {
        const next = await worker.step();
        if (id === live.current.game) {
          dispatch({ type: "append", frame: next.frame, notes: next.notes, ms: next.ms });
        }
      } catch (e) {
        setError(String(e));
        dispatch({ type: "pause" });
      } finally {
        live.current.busy = false;
      }
    }, wait);
    return () => clearTimeout(timer);
  }, [state, speed, worker]);

  const frame = state.frames[state.index];
  const notes = state.notes[state.index] ?? [];
  const ms = state.ms[state.index] ?? [];
  const colors = useMemo(() => seatColors(shown), [shown]);
  const players = shown.map((spec, seat) => ({ spec, seat }));
  const result = frame ? outcome(frame) : null;
  const pairings = useMemo(
    () =>
      index.map((e) => ({
        value: e.key,
        label: `${e.agents.map(agentName).join(" vs ")} (${e.games})`,
      })),
    [index],
  );
  const options = LIVE_AGENTS.map((s) => ({ value: s, label: agentName(s) }));
  const loading = worker.status.kind === "loading";

  return (
    <div className="grid gap-6 pt-6 lg:grid-cols-[280px_minmax(0,560px)_1fr]">
      <aside className="space-y-5">
        <div className="flex gap-1 rounded-full bg-pill p-1 text-[14px]">
          {(["live", "recorded"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={cn(
                "flex-1 rounded-full px-3 py-1.5",
                mode === m ? "bg-background font-medium shadow-sm" : "text-muted-foreground",
              )}
            >
              {m === "live" ? "Live game" : "Recorded"}
            </button>
          ))}
        </div>
        {mode === "live" ? (
          <div className="space-y-3">
            <Select
              label="Player 1"
              value={specs[0]}
              onChange={(v) => setSpecs([v, specs[1]])}
              options={options}
            />
            <Select
              label="Player 2"
              value={specs[1]}
              onChange={(v) => setSpecs([specs[0], v])}
              options={options}
            />
            <label className="block">
              <span className="text-[12.5px] font-medium text-muted-foreground">Seed</span>
              <input
                type="number"
                min={0}
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value) || 0)}
                className="mt-1 h-9 w-full rounded-md border border-input bg-background px-2 text-[14px]"
              />
            </label>
            <Select
              label="Search budget"
              value={String(budget)}
              onChange={(v) => setBudget(Number(v))}
              options={BUDGETS.map((b) => ({ value: String(b.timeScale), label: b.label }))}
            />
            <p className="text-[12.5px] leading-snug text-muted-foreground">
              {BUDGETS.find((b) => b.timeScale === budget)?.hint}. The agents run as Python in your
              browser; boards differ from the recorded games for the same seed.
            </p>
            <button
              type="button"
              onClick={startLive}
              disabled={loading}
              className="h-9 w-full rounded-md bg-foreground text-[14px] font-medium text-background disabled:opacity-50"
            >
              Start game
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            <Select label="Pairing" value={pairing} onChange={setPairing} options={pairings} />
            <Select
              label="Game"
              value={String(gameIndex)}
              onChange={(v) => setGameIndex(Number(v))}
              options={games.map((g, i) => {
                const r = recordedOutcome(g);
                const text = r.kind === "win" ? `${agentName(g.specs[r.seat])} wins` : "draw";
                return { value: String(i), label: `Seed ${g.seed} · ${text} · ${g.steps} steps` };
              })}
            />
            <p className="text-[12.5px] leading-snug text-muted-foreground">
              Round-robin games replayed from their recorded moves, exactly as played on the
              tournament CPU emulation.
            </p>
            <button
              type="button"
              onClick={startRecorded}
              disabled={loading || games.length === 0}
              className="h-9 w-full rounded-md bg-foreground text-[14px] font-medium text-background disabled:opacity-50"
            >
              Load game
            </button>
          </div>
        )}
        <p className="text-[12.5px] text-muted-foreground">
          {worker.status.kind === "idle" && "Python loads on first start (about 15 MB, once)."}
          {worker.status.kind === "loading" && `${worker.status.text}…`}
          {worker.status.kind === "ready" &&
            `Python ready in ${(worker.status.ms / 1000).toFixed(1)} s.`}
          {worker.status.kind === "error" && `Python failed: ${worker.status.text}`}
        </p>
        {error ? <p className="text-[12.5px] text-destructive">{error}</p> : null}
      </aside>

      <section>
        {frame ? (
          <BoardView frame={frame} colors={colors} />
        ) : (
          <div className="flex aspect-square items-center justify-center rounded-md border border-dashed border-border text-[14px] text-muted-foreground">
            {loading
              ? `${worker.status.kind === "loading" ? worker.status.text : ""}…`
              : "Pick two agents and start a game."}
          </div>
        )}
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <button
            type="button"
            aria-label="Previous step"
            onClick={() => dispatch({ type: "seek", index: state.index - 1 })}
            className="flex size-9 items-center justify-center rounded-md border border-border"
          >
            <SkipBack className="size-4" />
          </button>
          <button
            type="button"
            aria-label={state.playing ? "Pause" : "Play"}
            disabled={!frame}
            onClick={() => dispatch({ type: state.playing ? "pause" : "play" })}
            className="flex size-9 items-center justify-center rounded-md bg-foreground text-background disabled:opacity-50"
          >
            {state.playing ? <Pause className="size-4" /> : <Play className="size-4" />}
          </button>
          <button
            type="button"
            aria-label="Next step"
            onClick={() => dispatch({ type: "seek", index: state.index + 1 })}
            className="flex size-9 items-center justify-center rounded-md border border-border"
          >
            <SkipForward className="size-4" />
          </button>
          <div className="ml-auto flex gap-1">
            {SPEEDS.map((s, i) => (
              <button
                key={s.label}
                type="button"
                onClick={() => setSpeed(i)}
                className={cn(
                  "rounded-md px-2.5 py-1.5 text-[13.5px]",
                  speed === i ? "bg-pill font-medium" : "text-foreground/70",
                )}
              >
                {s.label}
              </button>
            ))}
          </div>
        </div>
        <input
          type="range"
          aria-label="Step"
          min={0}
          max={Math.max(state.frames.length - 1, 0)}
          value={state.index}
          onChange={(e) => dispatch({ type: "seek", index: Number(e.target.value) })}
          className="mt-4 w-full accent-[var(--brand)]"
        />
        <p className="mt-1 text-[13px] tabular-nums text-muted-foreground">
          Step {frame?.step ?? 0}
          {result?.kind === "win" && ` · ${agentName(shown[result.seat])} wins`}
          {result?.kind === "draw" && " · draw"}
        </p>
      </section>

      <aside className="space-y-3">
        {players.map(({ spec, seat }) => {
          const agent = frame?.agents[seat];
          return (
            <div key={seat} className="rounded-lg border border-border p-4">
              <div className="flex items-center gap-2.5">
                <span
                  className="flex size-6 items-center justify-center rounded-full text-[12px] font-bold text-white"
                  style={{ background: colors[seat] }}
                >
                  {seat + 1}
                </span>
                <span className="font-medium">{agentName(spec)}</span>
                {agent && !agent.alive ? (
                  <span className="ml-auto text-[12.5px] text-destructive">dead</span>
                ) : null}
              </div>
              {agent ? (
                <dl className="mt-3 grid grid-cols-4 gap-2 text-[12.5px]">
                  <div>
                    <dt className="text-muted-foreground">Ammo</dt>
                    <dd className="tabular-nums">{agent.ammo}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Range</dt>
                    <dd className="tabular-nums">{agent.strength}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Kick</dt>
                    <dd>{agent.kick ? "yes" : "no"}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Move</dt>
                    <dd className="tabular-nums">
                      {ms[seat] !== undefined ? `${ms[seat].toFixed(0)} ms` : "n/a"}
                    </dd>
                  </div>
                </dl>
              ) : null}
              {notes[seat] ? <NotePanel note={notes[seat]} /> : null}
            </div>
          );
        })}
      </aside>
    </div>
  );
}

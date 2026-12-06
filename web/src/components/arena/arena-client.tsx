"use client";

import { Pause, Play, SkipBack, SkipForward } from "lucide-react";
import { useSearchParams } from "next/navigation";
import {
  type ReactNode,
  useCallback,
  useEffect,
  useMemo,
  useReducer,
  useRef,
  useState,
} from "react";
import { BoardView } from "@/components/arena/board-view";
import { NotePanel } from "@/components/arena/note-panel";
import { useArenaWorker } from "@/components/arena/use-arena-worker";
import { Segmented } from "@/components/charts/sliding-tabs";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Slider } from "@/components/ui/slider";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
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

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5">
      <span className="text-xs text-neutral-500">{label}</span>
      {children}
    </div>
  );
}

function Picker({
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
    <Field label={label}>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger className="h-9 w-full">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {options.map((o) => (
            <SelectItem key={o.value} value={o.value}>
              {o.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </Field>
  );
}

export function ArenaClient() {
  const params = useSearchParams();
  const worker = useArenaWorker();
  const [mode, setMode] = useState<Mode>(params.get("pair") ? "recorded" : "live");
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
        const wanted = params.get("pair");
        const ours =
          entries.find((e) => e.key === wanted) ??
          entries.find((e) => e.agents.includes("snap:s7") && e.agents.includes("simple")) ??
          entries[0];
        if (ours) setPairing(ours.key);
      })
      .catch(() => setIndex([]));
  }, [params]);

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
    <div className="grid gap-6 lg:grid-cols-[280px_minmax(0,560px)_1fr] xl:gap-10">
      <aside className="flex flex-col gap-4">
        <Segmented
          options={[
            { id: "live", label: "Live game" },
            { id: "recorded", label: "Recorded" },
          ]}
          value={mode}
          onChange={(m) => setMode(m as Mode)}
          stretch
        />
        {mode === "live" ? (
          <>
            <Picker
              label="Player 1"
              value={specs[0]}
              onChange={(v) => setSpecs([v, specs[1]])}
              options={options}
            />
            <Picker
              label="Player 2"
              value={specs[1]}
              onChange={(v) => setSpecs([specs[0], v])}
              options={options}
            />
            <Field label="Seed">
              <Input
                type="number"
                min={0}
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value) || 0)}
                className="h-9"
              />
            </Field>
            <Picker
              label="Search budget"
              value={String(budget)}
              onChange={(v) => setBudget(Number(v))}
              options={BUDGETS.map((b) => ({ value: String(b.timeScale), label: b.label }))}
            />
            <p className="text-xs text-neutral-500">
              {BUDGETS.find((b) => b.timeScale === budget)?.hint}
            </p>
            <Button size="lg" onClick={startLive} disabled={loading}>
              Start game
            </Button>
          </>
        ) : (
          <>
            <Picker label="Pairing" value={pairing} onChange={setPairing} options={pairings} />
            <Picker
              label="Game"
              value={String(gameIndex)}
              onChange={(v) => setGameIndex(Number(v))}
              options={games.map((g, i) => {
                const r = recordedOutcome(g);
                const text = r.kind === "win" ? `${agentName(g.specs[r.seat])} wins` : "draw";
                return { value: String(i), label: `Seed ${g.seed} · ${text} · ${g.steps} steps` };
              })}
            />
            <Button size="lg" onClick={startRecorded} disabled={loading || games.length === 0}>
              Load game
            </Button>
          </>
        )}
        <p className="text-xs text-neutral-500">
          {worker.status.kind === "idle" && "Python loads on first start (about 15 MB)."}
          {worker.status.kind === "loading" && `${worker.status.text}…`}
          {worker.status.kind === "ready" &&
            `Python ready in ${(worker.status.ms / 1000).toFixed(1)} s`}
          {worker.status.kind === "error" && `Python failed: ${worker.status.text}`}
        </p>
        {error ? <p className="text-xs text-destructive">{error}</p> : null}
      </aside>

      <section>
        {frame ? (
          <BoardView frame={frame} colors={colors} />
        ) : (
          <div className="flex aspect-square items-center justify-center rounded-lg border border-dashed text-sm text-neutral-500">
            {loading
              ? `${worker.status.kind === "loading" ? worker.status.text : ""}…`
              : "Pick two agents and start a game"}
          </div>
        )}
        <div className="mt-4 flex flex-wrap items-center gap-1">
          <Button
            variant="outline"
            size="icon-lg"
            aria-label="Previous step"
            onClick={() => dispatch({ type: "seek", index: state.index - 1 })}
          >
            <SkipBack />
          </Button>
          <Button
            size="icon-lg"
            aria-label={state.playing ? "Pause" : "Play"}
            disabled={!frame}
            onClick={() => dispatch({ type: state.playing ? "pause" : "play" })}
          >
            {state.playing ? <Pause /> : <Play />}
          </Button>
          <Button
            variant="outline"
            size="icon-lg"
            aria-label="Next step"
            onClick={() => dispatch({ type: "seek", index: state.index + 1 })}
          >
            <SkipForward />
          </Button>
          <ToggleGroup
            type="single"
            value={String(speed)}
            onValueChange={(v) => v && setSpeed(Number(v))}
            className="ml-auto rounded-lg bg-neutral-100 p-0.5"
          >
            {SPEEDS.map((s, i) => (
              <ToggleGroupItem
                key={s.label}
                value={String(i)}
                className="h-8 rounded-md px-2.5 text-sm data-[state=on]:bg-background data-[state=on]:shadow-sm"
              >
                {s.label}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </div>
        <Slider
          aria-label="Step"
          min={0}
          max={Math.max(state.frames.length - 1, 0)}
          value={[state.index]}
          onValueChange={([v]) => dispatch({ type: "seek", index: v ?? 0 })}
          className="mt-5"
        />
        <p className="mt-2 text-xs text-neutral-500 tabular-nums">
          Step {frame?.step ?? 0}
          {result?.kind === "win" && ` · ${agentName(shown[result.seat])} wins`}
          {result?.kind === "draw" && " · draw"}
        </p>
      </section>

      <aside className="flex flex-col gap-3">
        {players.map(({ spec, seat }) => {
          const agent = frame?.agents[seat];
          return (
            <div key={seat} className="rounded-lg border p-4">
              <div className="flex items-center gap-2.5">
                <span
                  className="flex size-6 items-center justify-center rounded-full text-xs font-medium text-white"
                  style={{ background: colors[seat] }}
                >
                  {seat + 1}
                </span>
                <span className="font-serif text-lg">{agentName(spec)}</span>
                {agent && !agent.alive ? (
                  <span className="ml-auto rounded bg-destructive/10 px-1.5 py-0.5 text-[11px] text-destructive uppercase">
                    Dead
                  </span>
                ) : null}
              </div>
              {agent ? (
                <dl className="mt-3 grid grid-cols-4 gap-2 text-xs">
                  <div>
                    <dt className="text-neutral-500">Ammo</dt>
                    <dd className="text-sm tabular-nums">{agent.ammo}</dd>
                  </div>
                  <div>
                    <dt className="text-neutral-500">Range</dt>
                    <dd className="text-sm tabular-nums">{agent.strength}</dd>
                  </div>
                  <div>
                    <dt className="text-neutral-500">Kick</dt>
                    <dd className="text-sm">{agent.kick ? "yes" : "no"}</dd>
                  </div>
                  <div>
                    <dt className="text-neutral-500">Move</dt>
                    <dd className="text-sm tabular-nums">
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

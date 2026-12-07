"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { Frame, Note, StartState } from "@/lib/board";

export interface LiveState {
  frame: Frame;
  notes: (Note | null)[];
  ms: number[];
  actions: number[] | null;
}

export type WorkerStatus =
  | { kind: "idle" }
  | { kind: "loading"; text: string }
  | { kind: "ready"; ms: number }
  | { kind: "error"; text: string };

type Reply =
  | { type: "progress"; text: string }
  | { type: "ready"; ms: number }
  | { type: "error"; id?: number; text: string }
  | ({ type: "state"; id: number } & LiveState)
  | { type: "replay"; id: number; frames: Frame[] };

interface Pending {
  resolve: (value: unknown) => void;
  reject: (error: Error) => void;
}

/** Talks to public/arena-worker.mjs. The worker is created on first use. */
export function useArenaWorker() {
  const worker = useRef<Worker | null>(null);
  const pending = useRef(new Map<number, Pending>());
  const nextId = useRef(1);
  const [status, setStatus] = useState<WorkerStatus>({ kind: "idle" });

  const ensure = useCallback((): Worker => {
    if (worker.current) return worker.current;
    const w = new Worker("/arena-worker.mjs", { type: "module" });
    setStatus({ kind: "loading", text: "Starting Python" });
    w.onmessage = ({ data }: MessageEvent<Reply>) => {
      if (data.type === "progress") {
        setStatus({ kind: "loading", text: data.text });
        return;
      }
      if (data.type === "ready") {
        setStatus({ kind: "ready", ms: data.ms });
        return;
      }
      if (data.type === "error" && data.id === undefined) {
        setStatus({ kind: "error", text: data.text });
        for (const p of pending.current.values()) p.reject(new Error(data.text));
        pending.current.clear();
        return;
      }
      const id = data.id ?? 0;
      const waiting = pending.current.get(id);
      if (!waiting) return;
      pending.current.delete(id);
      if (data.type === "error") waiting.reject(new Error(data.text));
      else if (data.type === "replay") waiting.resolve(data.frames);
      else
        waiting.resolve({
          frame: data.frame,
          notes: data.notes,
          ms: data.ms,
          actions: data.actions,
        });
    };
    worker.current = w;
    return w;
  }, []);

  const request = useCallback(
    <T>(message: Record<string, unknown>): Promise<T> => {
      const w = ensure();
      const id = nextId.current++;
      return new Promise<T>((resolve, reject) => {
        pending.current.set(id, { resolve: resolve as (value: unknown) => void, reject });
        w.postMessage({ ...message, id });
      });
    },
    [ensure],
  );

  useEffect(() => () => worker.current?.terminate(), []);

  return {
    status,
    boot: ensure,
    newGame: (specs: [string, string], seed: number, timeScale: number) =>
      request<LiveState>({ type: "new", specs, seed, timeScale }),
    step: () => request<LiveState>({ type: "step" }),
    replay: (start: StartState, actions: [string, string]) =>
      request<Frame[]>({ type: "replay", start, actions }),
  };
}

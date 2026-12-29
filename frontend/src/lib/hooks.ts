import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./api";

export const messageOf = (e: unknown): string => (e instanceof Error ? e.message : "Something went wrong. Try again.");

let seen = new WeakMap<() => Promise<unknown>, unknown>();
export const forgetLoaded = () => { seen = new WeakMap(); };

/** Loads on mount and whenever `load` changes. Shows what it had last time at once, so going back to a screen is instant. */
export function useLoad<T>(load: () => Promise<T>) {
  const [data, show] = useState(() => seen.get(load) as T | undefined);
  const setData = useCallback((d: T) => { seen.set(load, d); show(d); }, [load]);
  const [error, setError] = useState<string>();
  const [gone, setGone] = useState(false); // there is no such thing, so trying again won't help
  const [turn, setTurn] = useState(0);
  useEffect(() => {
    let current = true;
    load().then((d) => { if (current) { setData(d); setError(undefined); } }, (e: unknown) => { if (current) { setError(messageOf(e)); setGone(e instanceof ApiError && e.status === 404); } });
    return () => { current = false; };
  }, [load, turn, setData]);
  return { data, error, gone, setData, reload: useCallback(() => setTurn((n) => n + 1), []) };
}

/** Runs one action at a time and turns a failure into a sentence. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const running = useRef(false);
  const run = useCallback(async (action: () => Promise<unknown>) => {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setError(undefined);
    try {
      await action();
    } catch (e) {
      if (!(e instanceof ApiError && e.code === "not_signed_in")) setError(messageOf(e));
    } finally {
      running.current = false;
      setBusy(false);
    }
  }, []);
  const clear = useCallback(() => setError(undefined), []);
  return { busy, error, run, clear };
}

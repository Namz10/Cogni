import { useEffect } from "react";
import { api } from "./api";

const AWAY_MS = 20 * 60_000; // gone for this long, coming back counts as opening the app
let arriving = true; // the app was just opened, and nothing has been done in it yet
const listeners = new Set<() => void>();

/** Whether this is a good moment to put a question in front of someone: they just came, and haven't started anything. */
export const justArrived = () => arriving;
export const settled = () => { arriving = false; };
export const onReturn = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };

/** Tells the server when the app is put away, so the next question is ready, and when it is open again, so nobody is called while they are here. */
export function usePresence(on: boolean): void {
  useEffect(() => {
    if (!on) return;
    let left = 0;
    const tell = (away: boolean) => void api.presence(away).catch(() => undefined); // nobody is waiting for this
    const change = () => {
      const away = document.visibilityState === "hidden";
      if (away) left = Date.now();
      tell(away);
      if (!away && left && Date.now() - left > AWAY_MS) { arriving = true; listeners.forEach((f) => f()); }
    };
    if (document.visibilityState === "visible") tell(false);
    document.addEventListener("visibilitychange", change);
    return () => document.removeEventListener("visibilitychange", change);
  }, [on]);
}

const PREFIX = "cogni-draft-";

/** Typed words that weren't sent yet, kept on this device until they are, or until someone signs out: phones close tabs by themselves. A browser that refuses to store anything only loses the draft, not the typing. */
export const draftOf = (id: string) => DRAFTS[id] ??= {
  read: () => { try { return localStorage.getItem(PREFIX + id) ?? ""; } catch { return ""; } },
  keep: (text: string) => { try { if (text) localStorage.setItem(PREFIX + id, text); else localStorage.removeItem(PREFIX + id); } catch { /* private window */ } },
};
const DRAFTS: Record<string, { read: () => string; keep: (text: string) => void }> = {};

const PLACE = "cogni-place"; // on the device, so a phone that drops the page doesn't lose it

/** The paragraph someone had reached in the part they are reading, and how far into it: some fill three screens of a phone. */
export function placeIn(part: string): string | undefined {
  try { const [saved, at] = (localStorage.getItem(PLACE) ?? "").split(" "); return saved === part ? at : undefined; } catch { return undefined; }
}
export function keepPlace(part: string, at?: string) {
  try { if (at) localStorage.setItem(PLACE, `${part} ${at}`); else localStorage.removeItem(PLACE); } catch { /* private window */ }
}

export const TIMER = "cogni-reading"; // on the device too: who picks up a paper book closes the tab
export function stopTimer() {
  try { localStorage.removeItem(TIMER); } catch { /* private window */ }
}

/** Nothing of one reader may be left for the next. */
export function forgetDrafts() {
  keepPlace("");
  stopTimer();
  try { for (const key of Object.keys(localStorage)) if (key.startsWith(PREFIX)) localStorage.removeItem(key); } catch { /* nothing was kept */ }
}

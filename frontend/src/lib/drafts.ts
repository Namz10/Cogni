const PREFIX = "cogni-draft-";

/** Typed words that weren't sent yet, kept in this tab. A browser that refuses to store anything only loses the draft, not the typing. */
export const draftOf = (id: string) => DRAFTS[id] ??= {
  read: () => { try { return sessionStorage.getItem(PREFIX + id) ?? ""; } catch { return ""; } },
  keep: (text: string) => { try { if (text) sessionStorage.setItem(PREFIX + id, text); else sessionStorage.removeItem(PREFIX + id); } catch { /* private window */ } },
};
const DRAFTS: Record<string, { read: () => string; keep: (text: string) => void }> = {};

const PLACE = "cogni-place"; // on the device, so a phone that drops the page doesn't lose it

/** The paragraph someone had reached in the part they are reading. */
export function placeIn(part: string): string | undefined {
  try { const [saved, at] = (localStorage.getItem(PLACE) ?? "").split(" "); return saved === part ? at : undefined; } catch { return undefined; }
}
export function keepPlace(part: string, at?: string) {
  try { if (at) localStorage.setItem(PLACE, `${part} ${at}`); else localStorage.removeItem(PLACE); } catch { /* private window */ }
}

/** Nothing of one reader may be left for the next. */
export function forgetDrafts() {
  keepPlace("");
  try { for (const key of Object.keys(sessionStorage)) if (key.startsWith(PREFIX)) sessionStorage.removeItem(key); } catch { /* nothing was kept */ }
}

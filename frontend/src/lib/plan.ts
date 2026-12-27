import type { Today } from "./api";

export const PAGES_PER_SITTING = 2; // the same as backend/app/domain/sittings.py
export const sittingAt = (page: number) => Math.ceil(page / PAGES_PER_SITTING);

/** Where the one button under Carry on leads. */
export function plan(t: Today): { action: "resume" | "library" | "own" | "finished" | "choose"; to: string } {
  const s = t.open_session, book = t.active_book;
  if (s) return { action: "resume", to: `/session/${s.id}` };
  if (!book) return { action: "choose", to: "/shelf" };
  if (book.library_slug) return t.next_page === null ? { action: "finished", to: "/shelf" } : { action: "library", to: `/read/${book.library_slug}/${sittingAt(t.next_page)}` };
  return { action: "own", to: `/with/${book.id}` };
}

/** The last seven days, oldest first, for the row of circles. */
export const week = (heat: Today["heat"]) => heat.slice(-7).map((d) => ({ ...d, letter: new Date(`${d.day}T12:00:00`).toLocaleDateString("en-IN", { weekday: "narrow" }) }));

import type { Today } from "./api";

export const PAGES_PER_SITTING = 2; // the same as backend/app/domain/sittings.py
export const sittingAt = (page: number) => Math.ceil(page / PAGES_PER_SITTING);

/** Where the one main button on Today leads, and how far along the day is. */
export function plan(t: Today): { action: "resume" | "library" | "own" | "finished" | "choose"; to: string; steps: ("done" | "now" | "todo")[] } {
  const s = t.open_session, book = t.active_book;
  const told = s ? !["logged", "capturing", "retelling"].includes(s.state) : false;
  const read = t.streak.pages_today > 0;
  const steps: ("done" | "now" | "todo")[] = !read ? ["now", "todo", "todo"] : s ? (told ? ["done", "done", "now"] : ["done", "now", "todo"]) : ["done", "done", "done"];
  if (s) return { action: "resume", to: `/session/${s.id}`, steps };
  if (!book) return { action: "choose", to: "/shelf", steps };
  if (book.library_slug) return t.next_page === null ? { action: "finished", to: "/shelf", steps } : { action: "library", to: `/read/${book.library_slug}/${sittingAt(t.next_page)}`, steps };
  return { action: "own", to: `/with/${book.id}`, steps };
}

/** The last seven days, oldest first, for the row of circles. */
export const week = (heat: Today["heat"]) => heat.slice(-7).map((d) => ({ ...d, letter: new Date(`${d.day}T12:00:00`).toLocaleDateString("en-IN", { weekday: "narrow" }) }));

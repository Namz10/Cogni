import type { Book, ChapterPlace, Today } from "./api";

export const PAGES_PER_SITTING = 2; // the same as backend/app/domain/sittings.py
export const sittingAt = (page: number) => Math.ceil(page / PAGES_PER_SITTING);

/** The next part of a book that is read here. */
export const nextPart = (b: Book) => `/read/${b.library_slug}/${b.last_page && b.last_page < b.total_pages! ? sittingAt(b.last_page + 1) : 1}`;

/** "Chapter 3, part 2 of 5". A long book by its chapters, a short one by its parts. */
export function placeName(place: ChapterPlace | null | undefined, sitting: number, sittings: number): string {
  if (!place?.chapter) return `Part ${sitting} of ${sittings}`;
  const name = /^[\p{Nd}.]+$|^[IVXLC]+$/u.test(place.chapter) ? `Chapter ${place.chapter}` : place.chapter; // some books only number them, in any script
  return place.chapter_parts > 1 ? `${name}, part ${place.chapter_part} of ${place.chapter_parts}` : name;
}

/** Where the one button under Carry on leads. A check comes before the book only while it still waits to be told, today. After that its results sit in the margin, and the book's own question leads. */
export function plan(t: Today): { action: "resume" | "library" | "own" | "finished" | "choose"; to: string } {
  const s = t.open_session, book = t.active_book;
  if (s && s.local_day === t.local_day && s.state !== "sealing") return { action: "resume", to: `/session/${s.id}` };
  if (!book) return { action: "choose", to: "/shelf" };
  if (book.library_slug) return t.next_page === null ? { action: "finished", to: "/shelf" } : { action: "library", to: `/read/${book.library_slug}/${sittingAt(t.next_page)}` };
  return { action: "own", to: `/with/${book.id}` };
}

/** The last seven days, oldest first, for the row of circles. */
export const week = (heat: Today["heat"]) => heat.slice(-7).map((d) => ({ ...d, letter: new Date(`${d.day}T12:00:00`).toLocaleDateString("en-IN", { weekday: "narrow" }) }));

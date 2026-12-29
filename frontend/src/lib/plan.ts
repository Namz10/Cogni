import type { Book, ChapterPlace, Today } from "./api";

export const PAGES_PER_SITTING = 2; // the same as backend/app/domain/sittings.py
/** What someone without an account tries first: the story the landing page asks about. */
export const SAMPLE = { slug: "speckled-band", part: 1 } as const;
export const sittingAt = (page: number) => Math.ceil(page / PAGES_PER_SITTING);

/** The next part of a book that is read here. */
export const nextPart = (b: Book) => `/read/${b.library_slug}/${b.last_page && b.last_page < b.total_pages! ? sittingAt(b.last_page + 1) : 1}`;

/** "Chapter 3, part 2 of 5". A long book by its chapters, a short one by its parts. */
/** Some books only number their chapters, in any script. */
export const chapterName = (name: string) => (/^[\p{Nd}.]+$|^[IVXLC]+$/u.test(name) ? `Chapter ${name}` : name);

export function placeName(place: ChapterPlace | null | undefined, sitting: number, sittings: number): string {
  if (!place?.chapter) return `Part ${sitting} of ${sittings}`;
  const name = chapterName(place.chapter);
  return place.chapter_parts > 1 ? `${name}, part ${place.chapter_part} of ${place.chapter_parts}` : name;
}

/** Where the one button under Carry on leads. A check comes before the book only if it is about this book, from today, and still waits to be told.
 * Not even then for someone who came by tapping the question on their phone: that question is what they came for. */
export function plan(t: Today, asked = false): { action: "resume" | "library" | "own" | "finished" | "choose"; to: string } {
  const s = t.open_session, book = t.active_book;
  if (s && !asked && s.step === "tell" && s.local_day === t.local_day && s.book_id === book?.id) return { action: "resume", to: `/session/${s.id}` };
  if (!book) return { action: "choose", to: "/shelf" };
  if (book.library_slug) return t.next_page === null ? { action: "finished", to: "/shelf" } : { action: "library", to: `/read/${book.library_slug}/${sittingAt(t.next_page)}` };
  return { action: "own", to: `/with/${book.id}` };
}

/** Seven days for the row of circles: the last seven, or for someone new the seven that begin with their first one. Nobody has missed a day before they came. */
export function week(heat: Today["heat"]) {
  const first = heat.findIndex((d) => d.pages > 0), from = Math.min(first < 0 ? heat.length - 1 : first, heat.length - 1);
  const start = heat.length - from >= 7 ? heat.length - 7 : from;
  return Array.from({ length: 7 }, (_, i) => {
    const day = new Date(`${heat[start]!.day}T12:00:00Z`);
    day.setUTCDate(day.getUTCDate() + i);
    const at = start + i;
    return { day: day.toISOString().slice(0, 10), pages: heat[at]?.pages ?? 0, today: at === heat.length - 1, ahead: at >= heat.length, letter: day.toLocaleDateString("en-IN", { weekday: "narrow", timeZone: "UTC" }) };
  });
}

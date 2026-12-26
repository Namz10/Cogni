import { expect, test } from "vitest";
import type { Today } from "./api";
import { plan, sittingAt, week } from "./plan";

const book = { id: "b", title: "T", author: null, total_pages: null, book_lang: "en-IN", lens: "story", hunt_question: null, status: "reading", created_at: "", library_slug: null, last_page: null } as const;
const today = (over: Partial<Today>, pages = 0): Today => ({
  local_day: "2026-12-26", streak: { days: 0, rest_days: 0, pages_today: pages, floor_met: false, goal_met: false }, floor_pages: 2, goal_pages: 10,
  active_book: null, next_page: null, due_ideas: [], due_actions: [], heat: [], previously: null, open_session: null, ...over,
});
const session = (state: "retelling" | "sealing") => ({ id: "s", book_id: "b", page_from: 1, page_to: 2, state });

test("there is always exactly one next thing to do", () => {
  expect(plan(today({}))).toEqual({ action: "choose", to: "/shelf", steps: ["now", "todo", "todo"] });
  expect(plan(today({ active_book: book }))).toMatchObject({ action: "own", to: "/with/b" });
  expect(plan(today({ active_book: { ...book, library_slug: "kabuliwala" }, next_page: 5 }))).toMatchObject({ action: "library", to: "/read/kabuliwala/3" });
  expect(plan(today({ active_book: { ...book, library_slug: "kabuliwala" }, next_page: null }))).toMatchObject({ action: "finished" });
});

test("an unfinished session comes before anything new", () => {
  expect(plan(today({ active_book: book, open_session: session("retelling") }, 2))).toEqual({ action: "resume", to: "/session/s", steps: ["done", "now", "todo"] });
  expect(plan(today({ active_book: book, open_session: session("sealing") }, 2)).steps).toEqual(["done", "done", "now"]);
  expect(plan(today({ active_book: book }, 2)).steps).toEqual(["done", "done", "done"]);
});

test("pages belong to the same sitting as on the server", () => {
  expect([1, 2, 3, 4, 5].map(sittingAt)).toEqual([1, 1, 2, 2, 3]);
});

test("the week is the last seven days, today last", () => {
  const heat = Array.from({ length: 10 }, (_, i) => ({ day: `2026-12-${17 + i}`, pages: i }));
  expect(week(heat).map((d) => d.pages)).toEqual([3, 4, 5, 6, 7, 8, 9]);
});

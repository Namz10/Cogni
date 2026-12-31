import { expect, test } from "vitest";
import { inside, isWhole, lines, pickAt, step, textOf, whole } from "./pick";

const text = "1. Begin the morning by saying to thyself, I shall meet with the busybody. All these things happen to them by reason of their ignorance.";
const holmes = "“Good-morning, madam,” said Mr. Holmes cheerily. “This is my friend, Dr. J. Watson.” He bowed.";
const hindi = "आनंदी चुप रही। फिर उसने कहा, ठीक है।";
const pages = [["One small house.", text], ["He came home. She slept."]];

test("a line is a sentence, and titles and numbers don't end one", () => {
  expect(lines(text, "en").map((s) => text.slice(...s))).toEqual([text.slice(0, 74), text.slice(75)]);
  expect(lines(holmes, "en").map((s) => holmes.slice(...s))).toEqual(["“Good-morning, madam,” said Mr. Holmes cheerily.", "“This is my friend, Dr. J. Watson.”", "He bowed."]);
  expect(lines(hindi, "hi").map((s) => hindi.slice(...s))).toEqual(["आनंदी चुप रही।", "फिर उसने कहा, ठीक है।"]);
  expect(lines("", "en")).toEqual([]);
});

test("a tap picks what is under it", () => {
  const at: [number, number] = [0, 1], tap = text.indexOf("busybody") + 3;
  expect(textOf(pages, pickAt(text, at, tap, "word", "en"))).toBe("busybody");
  expect(textOf(pages, pickAt(text, at, tap, "line", "en"))).toBe(text.slice(0, 74));
  const all = pickAt(text, at, tap, "paragraph", "en");
  expect([textOf(pages, all), isWhole(pages, all)]).toEqual([text, true]);
  expect(isWhole(pages, pickAt(text, at, tap, "line", "en"))).toBe(false);
});

test("the arrows go on from there and stop at the ends", () => {
  const first = pickAt(text, [0, 1], 0, "line", "en"), next = step(text, first, "line", 1, "en");
  expect(textOf(pages, next)).toBe(text.slice(75));
  expect(step(text, next, "line", 1, "en")).toEqual(next);
  expect(step(text, first, "line", -1, "en")).toEqual(first);
});

test("half a word becomes the whole word, across paragraphs too", () => {
  const start = text.indexOf("ignorance") + 2;
  expect(textOf(pages, whole(pages, { from: [0, 1], start, to: [0, 1], end: start + 3 }, "en")!)).toBe("ignorance");
  const over = whole(pages, { from: [0, 1], start, to: [1, 0], end: 6 }, "en")!;
  expect(textOf(pages, over)).toBe("ignorance. He came");
  expect(inside(over, [0, 0], 16)).toBeUndefined();
  expect(whole(pages, { from: [0, 0], start: 3, to: [0, 0], end: 4 }, "en")).toBeUndefined(); // only a space
});

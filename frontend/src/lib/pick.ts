/** What a reader picked on the page: a word, a line, a paragraph, or exactly the words they dragged over. */
export type At = [number, number]; // the page and the paragraph
export type Unit = "word" | "line" | "paragraph";
export interface Pick { from: At; start: number; to: At; end: number } // characters into the first and the last paragraph

export const later = (a: At, b: At) => a[0] > b[0] || (a[0] === b[0] && a[1] > b[1]);
const same = (a: At, b: At) => a[0] === b[0] && a[1] === b[1];
type Span = [number, number];

const TITLE = /(?:^|[\s("“‘'])(?:Mr|Mrs|Ms|Dr|St|Prof|Capt|Col|Rev|Esq|No|[A-Z])\.\s*$/;
function cut(text: string, by: "sentence" | "word", lang: string): Intl.SegmentData[] {
  return [...new Intl.Segmenter(lang, { granularity: by }).segment(text)];
}

/** Every line, by which we mean a sentence. "Mr. Holmes" and "1. Begin" are not cut in two. */
export function lines(text: string, lang: string): Span[] {
  const out: Span[] = [];
  let open = false; // the piece before doesn't end here
  for (const { segment, index } of cut(text, "sentence", lang)) {
    const last = out.at(-1), end = index + segment.trimEnd().length;
    if (last && (open || !/\p{L}/u.test(segment))) last[1] = end; else out.push([index, end]);
    open = TITLE.test(text.slice(out.at(-1)![0], end)) || !/\p{L}/u.test(text.slice(...out.at(-1)!));
  }
  return out.map(([a, b]): Span => [a + (text.slice(a, b).length - text.slice(a, b).trimStart().length), b]).filter(([a, b]) => b > a);
}

export function wordsIn(text: string, lang: string): Span[] {
  return cut(text, "word", lang).filter((w) => w.isWordLike).map((w): Span => [w.index, w.index + w.segment.length]);
}

const spans = (text: string, unit: Unit, lang: string): Span[] => (unit === "paragraph" ? [[0, text.length]] : unit === "line" ? lines(text, lang) : wordsIn(text, lang));

/** The word, line or paragraph at this place. */
export function pickAt(text: string, at: At, offset: number, unit: Unit, lang: string): Pick {
  const all = spans(text, unit, lang), [start, end] = all.find((s) => s[1] >= offset) ?? all.at(-1) ?? [0, text.length];
  return { from: at, start, to: at, end };
}

/** The next or the previous one in the same paragraph, for the arrow keys. */
export function step(text: string, now: Pick, unit: Unit, by: 1 | -1, lang: string): Pick {
  const all = spans(text, unit, lang), i = all.findIndex((s) => s[1] >= now.end), [start, end] = all[Math.min(all.length - 1, Math.max(0, (i < 0 ? all.length - 1 : i) + by))] ?? [0, text.length];
  return { from: now.to, start, to: now.to, end };
}

/** A finger rarely stops exactly between two words: half a word becomes the whole one, and loose spaces go. */
export function whole(pages: string[][], p: Pick, lang: string): Pick | undefined {
  const first = pages[p.from[0]]![p.from[1]]!, last = pages[p.to[0]]![p.to[1]]!;
  const start = wordsIn(first, lang).find(([a, b]) => a < p.start && p.start < b)?.[0] ?? p.start, end = wordsIn(last, lang).find(([a, b]) => a < p.end && p.end < b)?.[1] ?? p.end;
  const picked = { ...p, start, end };
  if (!/[\p{L}\p{N}]/u.test(textOf(pages, picked))) return undefined;
  const front = first.slice(start), back = last.slice(0, end);
  return { ...picked, start: start + front.length - front.trimStart().length, end: back.trimEnd().length };
}

/** Which characters of this paragraph are picked, if any. */
export function inside(p: Pick, at: At, length: number): Span | undefined {
  if (later(p.from, at) || later(at, p.to)) return undefined;
  return [same(at, p.from) ? p.start : 0, same(at, p.to) ? p.end : length];
}

export function textOf(pages: string[][], p: Pick): string {
  return pages.flatMap((page, i) => page.map((text, k) => { const s = inside(p, [i, k], text.length); return s ? text.slice(...s) : ""; })).filter(Boolean).join(" ").replace(/\s+/g, " ").trim();
}

export const isWhole = (pages: string[][], p: Pick) => same(p.from, p.to) && p.start === 0 && p.end >= pages[p.to[0]]![p.to[1]]!.trimEnd().length;

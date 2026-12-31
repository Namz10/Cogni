import { AskBox, MEANS, type Place, SIMPLY } from "../ask/Box";
import { Lumen } from "../lumen";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { keepPlace, placeIn } from "../lib/drafts";
import { useAction, useLoad } from "../lib/hooks";
import { type At, type Pick, type Unit, isWhole, later, pickAt, step, textOf, whole } from "../lib/pick";
import { chapterName, placeName } from "../lib/plan";
import { mayCall } from "../lib/push";
import { Link, go, smoothly } from "../lib/router";
import { Bones, Failure, Icon, Meter, ThemeSwitch, minutes, plural } from "../ui";

const SIZES = [1.0625, 1.1875, 1.3125, 1.5];
const SIZE = "cogni-text-size";

const atOf = (p: HTMLElement) => p.dataset.at!.split(",").map(Number) as At;
const paragraph = (at: At) => document.querySelector<HTMLElement>(`[data-at="${at.join(",")}"]`);

/** The words selected on the page, by dragging, a double click, or a long press on a phone. */
function selected(): Pick | undefined {
  const s = getSelection();
  if (!s?.rangeCount || s.isCollapsed) return undefined;
  const r = s.getRangeAt(0), over = [...document.querySelectorAll<HTMLElement>("[data-at]")].filter((p) => r.intersectsNode(p));
  const edge = (p: HTMLElement, node: Node, offset: number, outside: number) => (!p.contains(node) ? outside : node === p ? (offset ? p.textContent.length : 0) : offset);
  while (over.length > 1 && edge(over.at(-1)!, r.endContainer, r.endOffset, 1) === 0) over.pop(); // a triple click ends at the start of the next one
  const first = over[0], last = over.at(-1);
  return first && last && { from: atOf(first), start: edge(first, r.startContainer, r.startOffset, 0), to: atOf(last), end: edge(last, r.endContainer, r.endOffset, last.textContent.length) || last.textContent.length };
}

/** How far into the paragraph a tap was. */
function under(e: React.MouseEvent): number {
  const at = document.caretPositionFromPoint?.(e.clientX, e.clientY);
  return at?.offset ?? document.caretRangeFromPoint?.(e.clientX, e.clientY)?.startOffset ?? 0;
}

function rangeOf(p: Pick): Range | undefined {
  const a = paragraph(p.from)?.firstChild, b = paragraph(p.to)?.firstChild;
  if (!a || !b) return undefined;
  const r = document.createRange();
  r.setStart(a, p.start);
  r.setEnd(b, p.end);
  return r;
}

/** The paragraph in the middle of the screen, where someone reading most likely is. */
function middle(): Pick {
  const all = [...document.querySelectorAll<HTMLElement>("[data-at]")], p = all.find((p) => p.getBoundingClientRect().bottom > innerHeight * 0.45) ?? all.at(-1)!;
  return { from: atOf(p), start: 0, to: atOf(p), end: p.textContent.length };
}

const PAINTS = typeof CSS !== "undefined" && "highlights" in CSS; // an older browser colours the whole paragraph
const UNITS = [["word", "Word"], ["line", "Line"], ["paragraph", "Paragraph"]] as const;

/** One sitting of a library book: the page and nothing else. */
export function Reader({ slug, n, demo }: { slug: string; n: number; demo: boolean }) {
  const { data: s, error, gone, reload } = useLoad(useCallback(() => api.sitting(slug, n), [slug, n]));
  const [size, setSize] = useState(() => Math.min(SIZES.length - 1, Number(localStorage.getItem(SIZE) ?? 1) || 0));
  const [seen, setSeen] = useState(0);
  const { busy, error: failed, run } = useAction();
  const article = useRef<HTMLElement>(null);
  const [pick, setPick] = useState<Pick>();
  const [unit, setUnit] = useState<Unit>(); // none when they chose the words themselves
  const [asking, setAsking] = useState<{ now?: string; to?: At }>(); // `to` without a tap: the last paragraph on the screen
  const tapped = useRef(0); // where in the paragraph, so a line can become the word under the finger
  const book = useRef<Promise<string>>(undefined);
  const bookId = useCallback(() => (book.current ??= api.openBook(slug).then((b) => b.id, (e: unknown) => { book.current = undefined; throw e; })), [slug]);
  const far = useRef<At>([0, 0]); // the last paragraph that has been on the screen, so scrolling back up takes nothing away
  const lang = s?.lang.slice(0, 2) ?? "en", text = (at: At) => s!.pages[at[0]]![at[1]]!;
  const choose = (at: At, offset: number, u: Unit) => { setUnit(u); setPick(pickAt(text(at), at, offset, u, lang)); };
  const ask = (now?: string) => { if (pick) { getSelection()?.removeAllRanges(); setAsking({ now }); } else { setPick(middle()); setUnit("paragraph"); setAsking({ to: far.current }); } };
  const letGo = useCallback(() => { getSelection()?.removeAllRanges(); setPick(undefined); setUnit(undefined); }, []);
  const done = useCallback(() => {
    smoothly(() => { setAsking(undefined); letGo(); });
    if (pick) requestAnimationFrame(() => paragraph(pick.to)?.scrollIntoView({ block: "nearest" })); // back on the same line
  }, [pick, letGo]);
  const tap = (e: React.MouseEvent) => {
    if ((e.target as Element).closest(".pick-bar") || selected()) return; // the selection is taken up below
    if (asking && !matchMedia("(min-width: 1200px)").matches) return done(); // the page behind the sheet
    const p = (e.target as Element).closest<HTMLElement>("[data-at]");
    if (!p) return asking ? undefined : letGo();
    if (e.detail > 1) return;
    const at = atOf(p), offset = under(e), now = pickAt(text(at), at, offset, "line", lang);
    if (!asking && pick && textOf(s!.pages, pick) === textOf(s!.pages, now)) return letGo(); // the same line again
    tapped.current = offset;
    if (asking) setAsking({});
    choose(at, offset, "line");
  };
  /** For the keyboard: the page is one stop. Up and down choose a paragraph, left and right go line by line (or word by word), and Enter asks. */
  const keys = (e: React.KeyboardEvent<HTMLElement>) => {
    if (asking || !s) return;
    if (e.key === "Escape" && pick) { e.currentTarget.focus(); return letGo(); }
    if (e.key === "Enter" && pick && e.target === e.currentTarget) { e.preventDefault(); return ask(); }
    const down = e.key === "ArrowDown", right = e.key === "ArrowRight";
    if (!down && !right && e.key !== "ArrowUp" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    if (pick && (right || e.key === "ArrowLeft")) {
      const u = unit === "word" ? "word" : "line", next = unit === "paragraph" ? pickAt(text(pick.to), pick.to, right ? 0 : pick.end, u, lang) : step(text(pick.to), pick, u, right ? 1 : -1, lang);
      tapped.current = next.start; setUnit(u); setPick(next);
      return;
    }
    const all = [...e.currentTarget.querySelectorAll<HTMLElement>("[data-at]")], now = (pick ?? middle()).to;
    const i = all.findIndex((p) => String(atOf(p)) === String(now)) + (pick ? (down ? 1 : -1) : 0), p = all[Math.min(all.length - 1, Math.max(0, i))];
    if (p) { tapped.current = 0; choose(atOf(p), 0, "paragraph"); p.scrollIntoView({ block: "center" }); }
  };
  // Words they select themselves. On a phone the handles can still be moved afterwards, so this follows them.
  const pages = s?.pages, open = !!asking;
  useEffect(() => {
    if (!pages) return;
    let t = 0, held = false;
    const look = () => {
      clearTimeout(t);
      t = window.setTimeout(() => {
        const now = !held && !open && selected(), exact = now && whole(pages, now, lang);
        if (exact) { setPick(exact); setUnit(undefined); tapped.current = exact.start; }
      }, 200);
    };
    const press = (e: PointerEvent) => { held = e.pointerType === "mouse"; }, lift = () => { held = false; look(); };
    document.addEventListener("selectionchange", look);
    document.addEventListener("pointerdown", press);
    document.addEventListener("pointerup", lift);
    return () => { clearTimeout(t); document.removeEventListener("selectionchange", look); document.removeEventListener("pointerdown", press); document.removeEventListener("pointerup", lift); };
  }, [pages, lang, open]);
  // Painted over the page and not into it: changing the text would break the reader's own selection.
  useEffect(() => {
    const r = pick && PAINTS && rangeOf(pick);
    if (!r) return;
    CSS.highlights.set("picked", new Highlight(r));
    return () => { CSS.highlights.delete("picked"); };
  }, [pick]);
  const key = useRef(crypto.randomUUID()); // closing the book twice counts once

  useEffect(() => { document.title = s ? `${s.title} · Cogni` : "Reading · Cogni"; }, [s]);
  useEffect(() => { if (s?.place) api.prepareSitting(slug, n).catch(() => undefined); }, [s, slug, n]); // the check for this part, and the next two, while they read
  const part = `${slug}/${n}`;
  useEffect(() => {
    if (!s) return;
    const at = placeIn(part);
    const [where, into] = at?.split(";") ?? [], p = document.querySelector(`[data-at="${where}"]`);
    if (p) scrollTo({ top: p.getBoundingClientRect().top + scrollY - 90 + Number(into ?? 0) * p.clientHeight, behavior: "instant" }); // a phone that dropped the page brings them back to it
  }, [s, part]);
  useEffect(() => {
    if (!s) return;
    const measure = () => {
      const box = article.current?.getBoundingClientRect();
      if (!box) return;
      const hidden = Math.max(1, box.height + box.top + scrollY - innerHeight); // how far there is to scroll
      setSeen(Math.min(1, Math.max(0, scrollY / hidden)));
      const all = [...document.querySelectorAll<HTMLElement>("[data-at]")], top = all.find((p) => p.getBoundingClientRect().bottom > 90);
      const last = all.filter((p) => p.getBoundingClientRect().top < innerHeight * 0.9).at(-1);
      if (last && later(atOf(last), far.current)) far.current = atOf(last);
      if (top && scrollY > 0) { const b = top.getBoundingClientRect(); keepPlace(part, `${top.dataset.at};${(Math.max(0, 90 - b.top) / b.height).toFixed(3)}`); }
    };
    measure();
    addEventListener("scroll", measure, { passive: true });
    addEventListener("resize", measure);
    return () => { removeEventListener("scroll", measure); removeEventListener("resize", measure); };
  }, [s, size, part]);

  const resize = () => {
    const here = `[data-at="${middle().to.join(",")}"]`, top = document.querySelector(here)?.getBoundingClientRect().top ?? 0;
    const next = (size + 1) % SIZES.length;
    setSize(next);
    localStorage.setItem(SIZE, String(next));
    requestAnimationFrame(() => scrollBy({ top: (document.querySelector(here)?.getBoundingClientRect().top ?? top) - top, behavior: "instant" })); // the line they were on stays put
  };
  const close = () => { if (!demo) void mayCall(); return run(async () => { const { id } = await api.finishSitting(slug, n, key.current); keepPlace(part); go(`/after/${id}`, { replace: true }); }); };
  const left = s ? Math.ceil(minutes(s.words) * (1 - seen)) : 0;
  return (
    <div className="reader" style={{ "--size": `${SIZES[size]}rem` } as React.CSSProperties}>
      <div className="reader-bar">
        <button type="button" className="round" aria-label="Leave the book" onClick={() => go("/")}><Icon name="close" /></button>
        <Meter of={seen} />
        <button type="button" className="round" aria-label="Ask Lumen about this page" title="Ask Lumen" disabled={!s} onClick={() => ask()}><Lumen size={34} /></button>
        <button type="button" className="round" aria-label="Change the text size" onClick={resize}><Icon name="text" /></button>
        <ThemeSwitch />
      </div>
      <main>
        <article ref={article}>
          <Failure message={error} retry={gone ? undefined : reload} />
          {gone && <Link to="/shelf" className="button" style={{ marginTop: "1.25rem" }}>Go to your books</Link>}
          {!s && !error && <Bones label="Opening the book." heights={["4rem", "12rem", "9rem", "14rem"]} />}
          {s && <>
            <header lang={s.lang.slice(0, 2)}><h1>{s.title}</h1><p className="pencil" lang="en">{placeName(s.place, s.sitting, s.sittings)}. {seen > 0.8 ? "Almost there" : left > 1 ? `About ${plural(left, "minute")} left` : "About a minute left"}</p>
              <p className="pencil small" lang="en">Stuck? Tap a line, or select any words, and ask Lumen.</p>{s.sittings > 1 && <OtherPart slug={slug} n={n} of={s.sittings} chapters={s.chapters ?? []} />}</header>
            <div className="pages-of" lang={s.lang.slice(0, 2)} role="group" tabIndex={0} aria-label="The page. Choose a paragraph with the up and down arrows, or a line with left and right, and press Enter to ask Lumen about it." onClick={tap} onKeyDown={keys}>
              {s.pages.map((page, i) => (
                <section key={i}>{i > 0 && <p className="leaf-end" lang="en">page {s.page_from + i}</p>}{page.map((p, k) => <p key={k} data-at={`${i},${k}`} className={!PAINTS && pick && !later(pick.from, [i, k]) && !later([i, k], pick.to) ? "stuck" : undefined}>{p}</p>)}</section>
              ))}
              {pick && !asking && <PickBar pick={pick} unit={unit} size={size} onUnit={(u) => choose(pick.to, tapped.current, u)} onAsk={ask} />}
              <p className="sr" aria-live="polite">{pick && !asking ? textOf(s.pages, pick) : ""}</p>
            </div>
            <footer className="shut">
              <h2>That's the end of this part</h2>
              <p>Close the book, and these pages count. Then you choose what to do with them.</p>
              <button type="button" className="primary big" disabled={busy} onClick={close}>{busy ? "Closing…" : "Close the book"}</button>
              <Failure message={failed} />
            </footer>
          </>}
        </article>
      </main>
      {asking && pick && s && <AskSheet key={JSON.stringify(pick)} pick={pick} words={textOf(s.pages, pick)} lang={lang} now={asking.now} book={bookId} onClose={done}
        place={{ sitting: n, spot: pick.to, read_to: asking.to, ...(isWhole(s.pages, pick) ? {} : { words: textOf(s.pages, pick).slice(-3900) }) }} />}
    </div>
  );
}

/** Back to a part they want again, or on to the one they have reached in a copy of their own. A long book is found by its chapters, as on paper. */
function OtherPart({ slug, n, of, chapters }: { slug: string; n: number; of: number; chapters: { name: string; sitting: number }[] }) {
  const long = chapters.length > 1;
  const now = Math.max(0, chapters.filter((c) => c.sitting <= n).length - 1);
  const [chapter, setChapter] = useState(now);
  const [part, setPart] = useState(NaN);
  const start = long ? chapters[chapter]!.sitting : 1;
  const parts = long ? (chapters[chapter + 1]?.sitting ?? of + 1) - start : of;
  const to = start + (part || (long && chapter !== now ? 1 : NaN)) - 1;
  return (
    <details className="other-part small" lang="en"><summary>{long ? "Go to another chapter" : "Go to another part"}</summary>
      <form className="row" onSubmit={(e) => { e.preventDefault(); go(`/read/${slug}/${to}`); }}>
        {n > 1 && <Link to={`/read/${slug}/${n - 1}`} className="button"><Icon name="back" />{long ? "The part before" : `Part ${n - 1}`}</Link>}
        {long && <select aria-label="Chapter" value={chapter} onChange={(e) => { setChapter(Number(e.target.value)); setPart(NaN); }}>{chapters.map((c, i) => <option key={c.sitting} value={i}>{chapterName(c.name)}</option>)}</select>}
        {parts > 1 && <label className="row">Part <input className="pages" type="number" inputMode="numeric" min={1} max={parts} placeholder={long && chapter !== now ? "1" : undefined} value={part || ""} onChange={(e) => setPart(e.target.valueAsNumber)} /> of {parts}</label>}
        <button disabled={!to || to === n}>Open</button>
      </form>
    </details>
  );
}

/** Beside what they picked: how much of it, and what to do with it. On a phone it sits at the bottom, clear of the phone's own menu. */
function PickBar({ pick, unit, size, onUnit, onAsk }: { pick: Pick; unit?: Unit; size: number; onUnit: (u: Unit) => void; onAsk: (now?: string) => void }) {
  const bar = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const put = () => {
      const box = rangeOf(pick)?.getBoundingClientRect(), el = bar.current, page = el?.offsetParent?.getBoundingClientRect();
      if (!box || !el || !page) return;
      const high = el.offsetHeight, below = box.bottom + 10, above = box.top - high - 10;
      const top = below + high < innerHeight - 8 ? below : above > 70 ? above : Math.max(80, innerHeight - high - 16); // a long paragraph fills the screen: stay on it
      el.style.setProperty("--top", `${top - page.top}px`);
    };
    put();
    const box = rangeOf(pick)?.getBoundingClientRect(), hidden = box && bar.current && getComputedStyle(bar.current).position === "fixed" ? box.bottom + bar.current.offsetHeight + 12 - innerHeight : 0;
    if (unit && box && hidden > 0 && box.top - hidden > 70) scrollBy({ top: hidden, behavior: "smooth" }); // a tapped line isn't left behind the bar
    addEventListener("resize", put);
    return () => removeEventListener("resize", put);
  }, [pick, unit, size]);
  return (
    <div ref={bar} className="pick-bar in-lumen" role="toolbar" aria-label="Ask Lumen about what you picked" lang="en">
      <div className="units" role="group" aria-label="How much of it">{UNITS.map(([u, name]) => <button key={u} type="button" aria-pressed={u === unit} onClick={() => onUnit(u)}>{name}</button>)}</div>
      <button type="button" className="primary" onClick={() => onAsk(MEANS)}>What does this mean?</button>
      <button type="button" onClick={() => onAsk(SIMPLY)}>Say it simply</button>
      <button type="button" className="quiet" onClick={() => onAsk()}>Ask my own question</button>
    </div>
  );
}

/** Beside the page, never over the line itself where there's room. Closing it leaves the reader where they were. */
function AskSheet({ pick, place, words, lang, now, book, onClose }: { pick: Pick; place: Place; words: string; lang: string; now?: string; book: () => Promise<string>; onClose: () => void }) {
  const sheet = useRef<HTMLElement>(null);
  useEffect(() => {
    const back = document.activeElement;
    (now ? sheet.current : sheet.current?.querySelector("textarea"))?.focus({ preventScroll: true });
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    addEventListener("keydown", key);
    return () => { removeEventListener("keydown", key); if (back instanceof HTMLElement) back.focus({ preventScroll: true }); };
  }, [onClose, now]);
  useEffect(() => {
    const box = rangeOf(pick)?.getBoundingClientRect(), room = matchMedia("(min-width: 1200px)").matches ? innerHeight : innerHeight * 0.28; // what the sheet leaves free
    if (box && (box.top < 80 || box.bottom > room)) scrollBy({ top: box.top - 88, behavior: "smooth" });
  }, [pick]);
  return (
    <section ref={sheet} className="ask-sheet field-card in-lumen" role="dialog" aria-label="Ask Lumen" tabIndex={-1}>
      <div className="head"><h2>Ask Lumen</h2><button type="button" className="round quiet" aria-label="Close, and go on reading" onClick={onClose}><Icon name="close" /></button></div>
      <blockquote className="about" lang={lang}>{words}</blockquote>
      <AskBox book={book} place={place} now={now} />
      <p className="small">Lumen knows everything you've read of this book, up to {place.read_to ? "the furthest you've scrolled" : "what you picked"}, and nothing after it. <button type="button" className="quiet" onClick={() => void book().then((id) => go(`/ask/${id}`), () => undefined)}>What you asked before</button></p>
    </section>
  );
}

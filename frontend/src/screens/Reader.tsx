import { AskBox, type Place } from "../ask/Box";
import { Jugnu } from "../jugnu";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { placeName } from "../lib/plan";
import { go, smoothly } from "../lib/router";
import { Bones, Failure, Icon, Meter, ThemeSwitch, minutes, plural } from "../ui";

const SIZES = [1.0625, 1.1875, 1.3125, 1.5];
const SIZE = "cogni-text-size";

interface Stuck { at: [number, number]; words: string } // a paragraph, and the words selected in it

function selected(): Stuck | undefined {
  const s = getSelection(), words = s?.toString().trim().replace(/\s+/g, " ") ?? "";
  const from = s?.focusNode instanceof Element ? s.focusNode : s?.focusNode?.parentElement;
  const p = from?.closest<HTMLElement>("[data-at]");
  return words && p ? { at: p.dataset.at!.split(",").map(Number) as [number, number], words: words.length <= 300 ? words : "" } : undefined;
}

/** The paragraph in the middle of the screen: where someone reading most likely is. */
function middle(): Stuck {
  const all = [...document.querySelectorAll<HTMLElement>("[data-at]")];
  const here = all.find((p) => p.getBoundingClientRect().bottom > innerHeight * 0.45) ?? all.at(-1)!;
  return { at: here.dataset.at!.split(",").map(Number) as [number, number], words: "" };
}

/** One sitting of a library book: the page and nothing else. */
export function Reader({ slug, n }: { slug: string; n: number }) {
  const { data: s, error, reload } = useLoad(useCallback(() => api.sitting(slug, n), [slug, n]));
  const [size, setSize] = useState(() => Math.min(SIZES.length - 1, Number(localStorage.getItem(SIZE) ?? 1) || 0));
  const [seen, setSeen] = useState(0);
  const { busy, error: failed, run } = useAction();
  const article = useRef<HTMLElement>(null);
  const [stuck, setStuck] = useState<Stuck>();
  const [asking, setAsking] = useState(false);
  const picked = useRef<Stuck>(undefined);
  const book = useRef<Promise<string>>(undefined);
  const bookId = useCallback(() => (book.current ??= api.openBook(slug).then((b) => b.id, (e: unknown) => { book.current = undefined; throw e; })), [slug]);
  const grab = () => { picked.current = selected(); }; // before the tap on a button lets go of the selection
  const ask = () => { setStuck(picked.current ?? stuck ?? middle()); setAsking(true); };
  const done = useCallback(() => {
    smoothly(() => { setAsking(false); setStuck(undefined); });
    if (stuck) requestAnimationFrame(() => document.querySelector(`[data-at="${stuck.at.join(",")}"]`)?.scrollIntoView({ block: "nearest" })); // back on the same line
  }, [stuck]);
  const tap = (e: React.MouseEvent) => {
    const p = (e.target as Element).closest<HTMLElement>("[data-at]");
    if (!p || asking || (e.target as Element).closest("button")) return;
    const at = p.dataset.at!.split(",").map(Number) as [number, number];
    setStuck(!selected() && stuck && String(stuck.at) === String(at) ? undefined : { at, words: "" });
  };
  const key = useRef(crypto.randomUUID()); // closing the book twice counts once

  useEffect(() => { document.title = s ? `${s.title} · Cogni` : "Reading · Cogni"; }, [s]);
  useEffect(() => { if (s?.place) api.prepareSitting(slug, n).catch(() => undefined); }, [s, slug, n]); // the check for this part, and the next two, while they read
  useEffect(() => {
    if (!s) return;
    const measure = () => {
      const box = article.current?.getBoundingClientRect();
      if (box) setSeen(Math.min(1, Math.max(0, (innerHeight - box.top) / box.height)));
    };
    measure();
    addEventListener("scroll", measure, { passive: true });
    addEventListener("resize", measure);
    return () => { removeEventListener("scroll", measure); removeEventListener("resize", measure); };
  }, [s, size]);

  const resize = () => { const next = (size + 1) % SIZES.length; setSize(next); localStorage.setItem(SIZE, String(next)); };
  const close = () => run(async () => go(`/session/${(await api.finishSitting(slug, n, key.current)).id}`, { replace: true }));
  const skip = () => run(async () => { await api.finishSitting(slug, n, key.current, true); go("/", { replace: true }); });
  const left = s ? Math.ceil(minutes(s.words) * (1 - seen)) : 0;
  return (
    <div className="reader" style={{ "--size": `${SIZES[size]}rem` } as React.CSSProperties}>
      <div className="reader-bar">
        <button type="button" className="round" aria-label="Leave the book" onClick={() => go("/")}><Icon name="close" /></button>
        <Meter of={seen} />
        <button type="button" className="round" aria-label="Ask Jugnu about this page" title="Ask Jugnu" disabled={!s} onPointerDown={grab} onClick={ask}><Jugnu size={34} /></button>
        <button type="button" className="round" aria-label="Change the text size" onClick={resize}><Icon name="text" /></button>
        <ThemeSwitch />
      </div>
      <main>
        <article ref={article}>
          <Failure message={error} retry={reload} />
          {!s && !error && <Bones label="Opening the book." heights={["4rem", "12rem", "9rem", "14rem"]} />}
          {s && <>
            <header lang={s.lang.slice(0, 2)}><h1>{s.title}</h1><p className="pencil" lang="en">{placeName(s.place, s.sitting, s.sittings)}. {left > 1 ? `About ${plural(left, "minute")} left` : "Almost there"}</p>
              <p className="pencil small" lang="en">A line you can't follow? Tap it, and ask Jugnu.</p></header>
            <div lang={s.lang.slice(0, 2)} onClick={tap}>
              {s.pages.map((page, i) => (
                <section key={i}>{i > 0 && <p className="leaf-end" lang="en">page {s.page_from + i}</p>}{page.map((p, k) => {
                  const on = stuck?.at[0] === i && stuck.at[1] === k;
                  return <div key={k} className={on ? "stuck" : undefined}><p data-at={`${i},${k}`}>{p}</p>
                    {on && !asking && <button type="button" lang="en" onPointerDown={grab} onClick={ask}><Jugnu size={30} />Ask Jugnu about this</button>}</div>;
                })}</section>
              ))}
            </div>
            <footer className="shut">
              <h2>What do you remember?</h2>
              <p>Close the book, then say it in your own words. Cogni compares it with these pages and shows what you left out.</p>
              <button type="button" className="primary big" disabled={busy} onClick={close}>{busy ? (s.place ? "Getting it ready…" : "Closing…") : "Close the book"}</button>
              <Failure message={failed} />
              {failed && s.place && <button type="button" className="quiet" disabled={busy} onClick={skip}>Count these pages without a check</button>}
            </footer>
          </>}
        </article>
      </main>
      {asking && stuck && s && <AskSheet place={{ sitting: n, spot: stuck.at }} words={stuck.words} book={bookId} onClose={done} />}
    </div>
  );
}

/** Beside the page, never over the line itself where there's room. Closing it leaves the reader where they were. */
function AskSheet({ place, words, book, onClose }: { place: Place; words: string; book: () => Promise<string>; onClose: () => void }) {
  const sheet = useRef<HTMLElement>(null);
  useEffect(() => {
    const back = document.activeElement;
    sheet.current?.querySelector("textarea")?.focus({ preventScroll: true });
    document.querySelector(".stuck")?.scrollIntoView({ block: "start", behavior: "smooth" });
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    addEventListener("keydown", key);
    return () => { removeEventListener("keydown", key); if (back instanceof HTMLElement) back.focus({ preventScroll: true }); };
  }, [onClose]);
  return (
    <section ref={sheet} className="ask-sheet field-card" role="dialog" aria-label="Ask Jugnu">
      <div className="head"><h2>Ask Jugnu</h2><button type="button" className="round quiet" aria-label="Close, and go on reading" onClick={onClose}><Icon name="close" /></button></div>
      <AskBox book={book} place={place} start={words && `What does “${words}” mean here?`} />
      <p className="small">Jugnu sees up to the line you chose, and nothing after it.</p>
    </section>
  );
}

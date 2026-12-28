import { AskBox, type Place } from "../ask/Box";
import { Lumen } from "../lumen";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { keepPlace, placeIn } from "../lib/drafts";
import { useAction, useLoad } from "../lib/hooks";
import { placeName } from "../lib/plan";
import { mayCall } from "../lib/push";
import { Link, go, smoothly } from "../lib/router";
import { Bones, Failure, Icon, Meter, ThemeSwitch, minutes, plural } from "../ui";

const SIZES = [1.0625, 1.1875, 1.3125, 1.5];
const SIZE = "cogni-text-size";

type At = [number, number];
interface Stuck { at: At; words: string; to?: At } // a paragraph, the words selected in it, and without a tap, the last one on the screen
const atOf = (p: HTMLElement) => p.dataset.at!.split(",").map(Number) as At;

function selected(): Stuck | undefined {
  const s = getSelection(), words = s?.toString().trim().replace(/\s+/g, " ") ?? "";
  const from = s?.focusNode instanceof Element ? s.focusNode : s?.focusNode?.parentElement;
  const p = from?.closest<HTMLElement>("[data-at]");
  return words && p ? { at: atOf(p), words: words.length <= 300 ? words : "" } : undefined;
}

/** The paragraph in the middle of the screen, where someone reading most likely is, and the last one they can see. */
function middle(): Stuck {
  const all = [...document.querySelectorAll<HTMLElement>("[data-at]")];
  const here = all.find((p) => p.getBoundingClientRect().bottom > innerHeight * 0.45) ?? all.at(-1)!;
  const last = all.filter((p) => p.getBoundingClientRect().top < innerHeight * 0.9).at(-1) ?? here;
  return { at: atOf(here), words: "", to: atOf(last) };
}

/** One sitting of a library book: the page and nothing else. */
export function Reader({ slug, n, demo }: { slug: string; n: number; demo: boolean }) {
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
    const at = atOf(p);
    setStuck(!selected() && stuck && String(stuck.at) === String(at) ? undefined : { at, words: "" });
  };
  const key = useRef(crypto.randomUUID()); // closing the book twice counts once

  useEffect(() => { document.title = s ? `${s.title} · Cogni` : "Reading · Cogni"; }, [s]);
  useEffect(() => { if (s?.place) api.prepareSitting(slug, n).catch(() => undefined); }, [s, slug, n]); // the check for this part, and the next two, while they read
  const part = `${slug}/${n}`;
  useEffect(() => {
    if (!s) return;
    const at = placeIn(part);
    if (at && at !== "0,0") document.querySelector(`[data-at="${at}"]`)?.scrollIntoView({ block: "start" }); // a phone that dropped the page brings them back to it
  }, [s, part]);
  useEffect(() => {
    if (!s) return;
    const measure = () => {
      const box = article.current?.getBoundingClientRect();
      if (!box) return;
      const hidden = Math.max(1, box.height + box.top + scrollY - innerHeight); // how far there is to scroll
      setSeen(Math.min(1, Math.max(0, scrollY / hidden)));
      const top = [...document.querySelectorAll<HTMLElement>("[data-at]")].find((p) => p.getBoundingClientRect().bottom > 90);
      if (top && scrollY > 0) keepPlace(part, top.dataset.at);
    };
    measure();
    addEventListener("scroll", measure, { passive: true });
    addEventListener("resize", measure);
    return () => { removeEventListener("scroll", measure); removeEventListener("resize", measure); };
  }, [s, size, part]);

  const resize = () => {
    const here = `[data-at="${middle().at.join(",")}"]`, top = document.querySelector(here)?.getBoundingClientRect().top ?? 0;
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
        <button type="button" className="round" aria-label="Ask Lumen about this page" title="Ask Lumen" disabled={!s} onPointerDown={grab} onClick={ask}><Lumen size={34} /></button>
        <button type="button" className="round" aria-label="Change the text size" onClick={resize}><Icon name="text" /></button>
        <ThemeSwitch />
      </div>
      <main>
        <article ref={article}>
          <Failure message={error} retry={reload} />
          {!s && !error && <Bones label="Opening the book." heights={["4rem", "12rem", "9rem", "14rem"]} />}
          {s && <>
            <header lang={s.lang.slice(0, 2)}><h1>{s.title}</h1><p className="pencil" lang="en">{placeName(s.place, s.sitting, s.sittings)}. {seen > 0.8 ? "Almost there" : left > 1 ? `About ${plural(left, "minute")} left` : "About a minute left"}</p>
              <p className="pencil small" lang="en">A line you can't follow? Tap it, and ask Lumen.</p>{s.sittings > 1 && <OtherPart slug={slug} n={n} of={s.sittings} />}</header>
            <div lang={s.lang.slice(0, 2)} onClick={tap}>
              {s.pages.map((page, i) => (
                <section key={i}>{i > 0 && <p className="leaf-end" lang="en">page {s.page_from + i}</p>}{page.map((p, k) => {
                  const on = stuck?.at[0] === i && stuck.at[1] === k;
                  return <div key={k} className={on ? "stuck" : undefined}><p data-at={`${i},${k}`}>{p}</p>
                    {on && !asking && <button type="button" lang="en" onPointerDown={grab} onClick={ask}><Lumen size={30} />Ask Lumen about this</button>}</div>;
                })}</section>
              ))}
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
      {asking && stuck && s && <AskSheet place={{ sitting: n, spot: stuck.at, read_to: stuck.to }} words={stuck.words} book={bookId} onClose={done} />}
    </div>
  );
}

/** Back to a part they want again, or on to the one they have reached in a copy of their own. */
function OtherPart({ slug, n, of }: { slug: string; n: number; of: number }) {
  const [to, setTo] = useState(NaN);
  return (
    <details className="other-part small" lang="en"><summary>Go to another part</summary>
      <form className="row" onSubmit={(e) => { e.preventDefault(); go(`/read/${slug}/${to}`); }}>
        {n > 1 && <Link to={`/read/${slug}/${n - 1}`} className="button"><Icon name="back" />Part {n - 1}</Link>}
        <label className="row">Part <input className="pages" type="number" inputMode="numeric" required min={1} max={of} value={to || ""} onChange={(e) => setTo(e.target.valueAsNumber)} /> of {of}</label>
        <button disabled={!to || to === n}>Open</button>
      </form>
    </details>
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
    <section ref={sheet} className="ask-sheet field-card in-lumen" role="dialog" aria-label="Ask Lumen">
      <div className="head"><h2>Ask Lumen</h2><button type="button" className="round quiet" aria-label="Close, and go on reading" onClick={onClose}><Icon name="close" /></button></div>
      <AskBox book={book} place={place} start={words && `What does “${words}” mean here?`} />
      <p className="small">Lumen sees up to {place.read_to ? "the end of what's on your screen" : "the line you chose"}, and nothing after it.</p>
    </section>
  );
}

import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { placeName } from "../lib/plan";
import { go } from "../lib/router";
import { Bones, Failure, Icon, Meter, ThemeSwitch, minutes, plural } from "../ui";

const SIZES = [1.0625, 1.1875, 1.3125, 1.5];
const SIZE = "cogni-text-size";

/** One sitting of a library book: the page and nothing else. */
export function Reader({ slug, n }: { slug: string; n: number }) {
  const { data: s, error, reload } = useLoad(useCallback(() => api.sitting(slug, n), [slug, n]));
  const [size, setSize] = useState(() => Math.min(SIZES.length - 1, Number(localStorage.getItem(SIZE) ?? 1) || 0));
  const [seen, setSeen] = useState(0);
  const { busy, error: failed, run } = useAction();
  const article = useRef<HTMLElement>(null);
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
        <button type="button" className="round" aria-label="Change the text size" onClick={resize}><Icon name="text" /></button>
        <ThemeSwitch />
      </div>
      <main>
        <article ref={article}>
          <Failure message={error} retry={reload} />
          {!s && !error && <Bones label="Opening the book." heights={["4rem", "12rem", "9rem", "14rem"]} />}
          {s && <>
            <header lang={s.lang.slice(0, 2)}><h1>{s.title}</h1><p className="pencil" lang="en">{placeName(s.place, s.sitting, s.sittings)}. {left > 1 ? `About ${plural(left, "minute")} left` : "Almost there"}</p></header>
            <div lang={s.lang.slice(0, 2)}>
              {s.pages.map((page, i) => (
                <section key={i}>{i > 0 && <p className="leaf-end" lang="en">page {s.page_from + i}</p>}{page.map((p, k) => <p key={k}>{p}</p>)}</section>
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
    </div>
  );
}

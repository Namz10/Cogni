import { useCallback, useEffect, useState } from "react";
import { Cover } from "../cover";
import { Lumen } from "../lumen";
import { type DoubtRoom, type Lang, type Me, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { nextPart } from "../lib/plan";
import { Link, go, smoothly } from "../lib/router";
import { timing } from "../screens/Companion";
import { LanguagePicker } from "../screens/Landing";
import { Pages } from "../session/Pages";
import { Bones, Failure, Field, Icon, Page, Working, plural } from "../ui";
import { AskBox, Before } from "./Box";

const Back = ({ to = "/", name = "Home" }) => <div><Link to={to} className="button quiet"><Icon name="back" />{name}</Link></div>;

/** Which book the doubt is about. */
export function AskWhich({ me }: { me: Me }) {
  const { data: books, error, reload } = useLoad(api.books);
  const [title, setTitle] = useState("");
  const [lang, setLang] = useState<Lang>(me.is_demo ? "en-IN" : me.speak_lang);
  const { busy, error: failed, run } = useAction();
  // Paused, so a book they only have a question about doesn't take the place of the one they are reading. Logging its pages wakes it.
  const add = () => run(async () => go(`/ask/${(await api.addBook({ title, author: null, book_lang: lang, lens: "absorb", hunt_question: null, status: "paused" })).id}`));
  return (
    <Page title="Ask Lumen" before={<Back />}>
      <section className="field-card meet">
        <Lumen glow="lit" size={130} />
        <div className="stack"><p className="reading">Stuck on a word, a long sentence, or a line that means more than it says? Lumen makes it simple.</p>
          <p>Lumen sees only the pages you've read, so it can't spoil the rest.</p></div>
      </section>
      <Failure message={error} retry={reload} />
      <section className="section"><h2>Which book are you stuck in?</h2>
        {!books && !error && <Bones label="Fetching your books." heights={["5rem"]} />}
        {books && books.length > 0 && <ul className="picks">{books.map((b) => (
          <li key={b.id}><Link to={`/ask/${b.id}`} className="pickbook"><Cover title={b.title} slug={b.library_slug} small /><strong>{b.title}</strong><Icon name="next" /></Link></li>
        ))}</ul>}
        {books && <form className="card stack wide" onSubmit={(e) => { e.preventDefault(); void add(); }}>
          <Field label={books.length ? "Or another book you have with you" : "The name of the book you have with you"}><input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} /></Field>
          <Field label="The book is printed in"><LanguagePicker value={lang} onChange={setLang} /></Field>
          <Failure message={failed} />
          <button className="primary big" style={{ justifySelf: "start" }} disabled={busy || !title.trim()}>{busy ? "One moment…" : "Next"}</button>
        </form>}
        <p className="pencil">No book with you? <Link to="/shelf?add">Find a free one</Link> and ask while you read it here.</p>
      </section>
    </Page>
  );
}

/** Reads the room, and keeps reading it while Lumen is still going through new pages. */
function useRoom(id: string) {
  const { data: room, error, setData, reload } = useLoad(useCallback(() => api.doubts(id), [id]));
  useEffect(() => {
    if (!room?.reading) return;
    const t = setTimeout(reload, 1500);
    return () => clearTimeout(t);
  }, [room, reload]);
  return { room, error, setRoom: setData, reload };
}

/** One book: the pages Lumen can see, one question, one answer. */
export function Ask({ id }: { id: string }) {
  const { room, error, setRoom, reload } = useRoom(id);
  const [adding, setAdding] = useState(false);
  const [start] = useState(() => new URLSearchParams(location.search).get("q")?.slice(0, 800) ?? ""); // the question they left open after a check
  const book = useCallback(() => Promise.resolve(id), [id]);
  if (!room) return <Page title="Ask Lumen" before={<Back to="/ask" name="Books" />}><Failure message={error} retry={reload} />{!error && <Bones label="Opening your book." heights={["16rem"]} />}</Page>;
  const { book: b, pages, parts_read, reading, unreadable } = room;
  const here = !!b.library_slug, some = here ? parts_read > 0 : pages.length > 0;
  const show = (on: boolean) => smoothly(() => setAdding(on));
  const form = !here && !reading && (adding || !some);
  return (
    <Page title="Ask Lumen" before={<Back to="/ask" name="Books" />}>
      <p className="pencil"><cite>{b.title}</cite>{some && `. Lumen can see ${here ? `the ${parts_read === 1 ? "part" : `${parts_read} parts`} you've read` : listed(pages)}, and nothing after.`}</p>
      <Failure message={error} retry={reload} />
      {unreadable.length > 0 && !reading && <Failure message={`I couldn't read ${listed(unreadable)}. Take the photo again, flat and in good light.`} />}
      {reading > 0 && <section className="field-card"><Working>Reading your {plural(reading, "page")}. About ten seconds.</Working></section>}
      {form && (
        <section className="field-card section">
          <div><h2>{some ? "Add more pages" : "First, show Lumen your pages"}</h2><p>Only ones you've already read. The page you're stuck on is enough.</p></div>
          <Pages anyPage from={pages.length ? pages.at(-1)! + 1 : (b.last_page ?? 0) + (timing(id) || !b.last_page ? 1 : 0)} to={20_000} keeps="the page text after a day"
            send={async (...sent) => { const next: DoubtRoom = await api.showPages(id, ...sent); smoothly(() => { setAdding(false); setRoom(next); }); }} />
          {some && <div><button type="button" className="quiet" onClick={() => show(false)}>Not now</button></div>}
        </section>
      )}
      {here && !some && (
        <section className="field-card section"><h2>Read a little first</h2><p>Open the book, and when a line stops you, tap it and ask. Lumen sees only up to that line.</p>
          <div><Link to={nextPart(b)} className="button primary big">Open the book</Link></div></section>
      )}
      {some && !form && !reading && <section className="field-card"><AskBox book={book} start={start} onNext={reload} /></section>}
      {some && !form && !reading && <div className="row">{here ? <Link to={nextPart(b)} className="button">Go on reading</Link> : <button type="button" onClick={() => show(true)}><Icon name="camera" />Add more pages</button>}</div>}
      <Before doubts={room.doubts} onChange={reload} />
    </Page>
  );
}

/** "page 4", "pages 4 to 6 and 9" */
export function listed(pages: number[]): string {
  const runs: [number, number][] = [];
  for (const p of pages) {
    const last = runs.at(-1);
    if (last && p === last[1] + 1) last[1] = p; else runs.push([p, p]);
  }
  const names = runs.map(([a, z]) => (a === z ? `${a}` : z === a + 1 ? `${a} and ${z}` : `${a} to ${z}`));
  return `${pages.length === 1 ? "page" : "pages"} ${names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]}`;
}

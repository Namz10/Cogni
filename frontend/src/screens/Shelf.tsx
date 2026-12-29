import { useEffect, useState } from "react";
import { Cover } from "../cover";
import { type AfterReading, type Book, type BookStatus, type FoundBook, LANGUAGES, type Lang, type Lens, type Me, type NewBook, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { PAGES_PER_SITTING, nextPart, placeName, sittingAt } from "../lib/plan";
import { Link, go, smoothly } from "../lib/router";
import { Bones, Failure, Field, Icon, Meter, Page, Working } from "../ui";
import { Finished } from "./After";
import { LanguagePicker } from "./Landing";
import { Rail } from "./Home";

const STATUS: Record<BookStatus, string> = { reading: "Reading", paused: "Not reading now", finished: "Finished", quit: "Let go" };
const LENSES: [Lens, string, string][] = [
  ["absorb", "To understand it", "Cogni looks for the main ideas."],
  ["hunt", "To answer a question", "Only what bears on your question counts."],
  ["story", "For the story", "What happened, to whom, and why."],
];

/** Any book by its name. A free one opens here; for the rest, the reader adds pages. */
export function FindBook({ me, onCancel }: { me: Me; onCancel: () => void }) {
  const [title, setTitle] = useState("");
  const [author, setAuthor] = useState("");
  const [found, setFound] = useState<{ matches: FoundBook[]; protected: boolean }>();
  const [own, setOwn] = useState(false);
  const [opening, setOpening] = useState<FoundBook>();
  const { busy, error, run } = useAction();
  if (own) return <AddBook me={me} title={title} author={author} onAdded={(b) => go(`/check/${b.id}`)} onCancel={() => smoothly(() => setOwn(false))} />;
  const find = () => run(async () => { const f = await api.findBook(title, author || null); smoothly(() => setFound(f)); });
  const open = (b: FoundBook) => run(async () => { setOpening(b); try { go(nextPart(await api.openBook(b.ref))); } finally { setOpening(undefined); } });
  const change = (set: (v: string) => void) => (e: React.ChangeEvent<HTMLInputElement>) => { set(e.target.value); setFound(undefined); };
  return (
    <section className="card section" aria-label="Add a book">
      <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void find(); }}>
        <Field label="Title, or a writer"><input autoFocus required maxLength={300} value={title} onChange={change(setTitle)} /></Field>
        <Field label="Author (optional)" hint="It helps to find the right one."><input maxLength={300} value={author} onChange={change(setAuthor)} /></Field>
        {!found && <div className="row"><button className="primary big" disabled={busy || !title.trim()}>{busy ? <Looking /> : "Find it"}</button><button type="button" onClick={() => smoothly(() => setOwn(true))}>I have my own copy</button><button type="button" className="quiet" onClick={onCancel}>Cancel</button></div>}
      </form>
      <div className="section" role="status">
        {opening && <Working>Fetching the whole of {opening.title}. {opening.source === "wikisource" ? "One moment." : "This takes up to 20 seconds, once."}</Working>}
        {found && !opening && found.matches.length > 0 && <>
          <h2>{found.matches.length > 3 ? "Free to read here" : found.matches.length === 1 ? "Is this the one?" : "Which one is yours?"}</h2>
          <Picks books={found.matches} busy={busy} open={open} />
          <div><button type="button" className="quiet" onClick={() => smoothly(() => setOwn(true))}>I have my own copy, or it's not here</button></div>
        </>}
        {found && !found.matches.length && <>
          <h2>We couldn't find a free copy of {title.trim()}.</h2>
          <p>{found.protected ? "Someone may still hold the rights in India." : "It may still be in copyright, or spelled another way."} If you have the book, add photos or a PDF of the pages you read. Then you can check your memory on them.</p>
          <div className="row"><button type="button" className="primary big" onClick={() => smoothly(() => setOwn(true))}><Icon name="camera" />Add my pages</button><button type="button" className="quiet" onClick={onCancel}>Not now</button></div>
        </>}
      </div>
      <Failure message={error} />
      {!found && !opening && <Classics me={me} busy={busy} open={open} />}
    </section>
  );
}

/** A search that takes long asks an AI what was meant. Say so, or it looks stuck. */
function Looking() {
  const [long, setLong] = useState(false);
  useEffect(() => { const t = setTimeout(() => setLong(true), 5000); return () => clearTimeout(t); }, []);
  return long ? "Still looking…" : "Looking…";
}

const Picks = ({ books, busy, open }: { books: FoundBook[]; busy: boolean; open: (b: FoundBook) => void }) => (
  <ul className="picks">{books.map((b) => (
    <li key={b.ref}><button type="button" className="pickbook" disabled={busy} onClick={() => open(b)}><Cover title={b.title} slug={b.ref} small />
      <span><strong lang={tongue(b.lang)}>{b.title}</strong><br /><span className="pencil small"><span lang={tongue(b.lang)}>{b.author}</span>. {b.lang === "en-IN" ? "Free to read here" : `In ${named(b.lang)}, free to read here`}</span></span><Icon name="next" /></button></li>
  ))}</ul>
);

const tongue = (lang: Lang) => lang === "od-IN" ? "or" : lang.slice(0, 2);
const named = (lang: Lang) => LANGUAGES[lang].match(/\((.+)\)/)?.[1] ?? LANGUAGES[lang]; // the English name, from "हिन्दी (Hindi)"

/** Whole novels in Indian languages, for a reader who doesn't have a title in mind. Their own language comes first. */
function Classics({ me, busy, open }: { me: Me; busy: boolean; open: (b: FoundBook) => void }) {
  const { data } = useLoad(api.classics);
  const [picked, setPicked] = useState<Lang>();
  if (!data?.length) return null; // an extra: if it doesn't load, finding by name still works
  const langs = (Object.keys(LANGUAGES) as Lang[]).filter((l) => data.some((b) => b.lang === l));
  const lang = picked ?? (langs.includes(me.speak_lang) ? me.speak_lang : langs[0]!);
  return (
    <div className="section classics">
      <h2>Or pick a classic in your language</h2>
      <div className="choices" role="group" aria-label="Language">{langs.map((l) => <label key={l}><input type="radio" name="classics" checked={l === lang} onChange={() => setPicked(l)} /><span lang={tongue(l)}>{LANGUAGES[l].split(" (")[0]}</span></label>)}</div>
      <Picks books={data.filter((b) => b.lang === lang)} busy={busy} open={open} />
    </div>
  );
}

export function AddBook({ me, onAdded, onCancel, title = "", author = "" }: { me: Me; onAdded: (b: Book) => void; onCancel?: () => void; title?: string; author?: string }) {
  const [book, setBook] = useState<NewBook>({ title, author: author || null, book_lang: me.speak_lang, lens: "absorb", hunt_question: null });
  const { busy, error, run } = useAction();
  const set = (changes: Partial<NewBook>) => setBook({ ...book, ...changes });
  return (
    <form className="card stack wide" style={{ gap: "1.25rem" }} onSubmit={(e) => { e.preventDefault(); void run(async () => onAdded(await api.addBook({ ...book, author: book.author || null, hunt_question: book.lens === "hunt" ? book.hunt_question : null }))); }}>
      <div className="row" style={{ alignItems: "start", flexWrap: "nowrap", gap: "1.25rem" }}>
        <div style={{ width: "7rem", flex: "none" }}><Cover title={book.title || "Your book"} author={book.author} /></div>
        <div className="stack wide" style={{ flex: 1 }}>
          <Field label="Title"><input autoFocus required maxLength={300} value={book.title} onChange={(e) => set({ title: e.target.value })} /></Field>
          <Field label="Author (optional)"><input maxLength={300} value={book.author ?? ""} onChange={(e) => set({ author: e.target.value })} /></Field>
        </div>
      </div>
      <Field label="The book is printed in" hint="It can differ from the language you speak."><LanguagePicker value={book.book_lang} onChange={(book_lang) => set({ book_lang })} /></Field>
      <fieldset className="field"><legend>Why are you reading it?</legend>
        <div className="choices">{LENSES.map(([lens, name]) => <label key={lens}><input type="radio" name="lens" checked={book.lens === lens} onChange={() => set({ lens })} />{name}</label>)}</div>
        <small className="hint">{LENSES.find(([l]) => l === book.lens)![2]}</small>
      </fieldset>
      {book.lens === "hunt" && <Field label="What question?"><input required maxLength={300} value={book.hunt_question ?? ""} onChange={(e) => set({ hunt_question: e.target.value })} /></Field>}
      <Failure message={error} />
      <div className="row"><button className="primary big" disabled={busy}>{busy ? "Adding…" : "Add this book"}</button>{onCancel && <button type="button" className="quiet" onClick={onCancel}>Cancel</button>}</div>
    </form>
  );
}

const nextFor = (b: Book) => b.library_slug ? nextPart(b) : `/check/${b.id}`;

export function Shelf({ me }: { me: Me }) {
  const { data: books, error, setData, reload } = useLoad(api.books);
  const { data: library } = useLoad(api.library);
  const [adding, setAdding] = useState(() => location.search === "?add");
  const { busy, error: failed, run } = useAction();
  const [ended, setEnded] = useState<{ title: string; f: NonNullable<AfterReading["finished"]> }>();
  const [leaving, setLeaving] = useState<string>();
  const remove = (b: Book) => run(async () => { await api.removeBook(b.id); setLeaving(undefined); setData(books!.filter((x) => x.id !== b.id)); });
  const change = (b: Book, status: BookStatus) => run(async () => { const now = await api.updateBook(b.id, { status }); setData(books!.map((x) => (x.id === b.id ? now : x)));
    // Only they know when a book of their own is over. It took more than one read here, and gets the same end.
    const end = status === "finished" && !b.library_slug ? await api.finishedBook(b.id) : null;
    smoothly(() => setEnded(end ? { title: b.title, f: end } : undefined));
    if (end) scrollTo({ top: 0, behavior: "instant" });
  });
  const waiting = library?.filter((l) => !books?.some((b) => b.library_slug === l.slug));
  const upNext = (b: Book) => { const l = library?.find((x) => x.slug === b.library_slug); return l && l.done.length === l.sittings ? "read it again" : placeName(l?.next_place, b.last_page! < b.total_pages! ? sittingAt(b.last_page! + 1) : 1, b.total_pages! / PAGES_PER_SITTING).replace(/^Part /, "part "); };
  const toggle = (on: boolean) => smoothly(() => setAdding(on));
  return (
    <Page title="Books">
      <Failure message={error ?? failed} retry={error ? reload : undefined} />
      {ended && <div role="status" className="section"><p>You finished <cite>{ended.title}</cite>.</p><Finished f={ended.f} own /></div>}
      {adding ? <FindBook me={me} onCancel={() => toggle(false)} />
        : <div><button type="button" className="primary big" onClick={() => toggle(true)}><Icon name="plus" />Add a book</button></div>}
      {!books && !error && <Bones label="Fetching your books." heights={["16rem"]} />}
      {books && books.length > 0 && (
        <section className="section"><h2>On your shelf</h2>
          <ul className="plank">{books.map((b) => (
            <li key={b.id} className="shelf-item">
              <Link to={nextFor(b)} className="book"><Cover title={b.title} author={b.author} slug={b.library_slug} /><strong>{b.title}</strong>
                {b.hunt_question && <span className="small pencil">Looking for: {b.hunt_question}</span>}
                {b.total_pages ? <Meter of={(b.last_page ?? 0) / b.total_pages} /> : null}
                <span className="small pencil num">{b.library_slug && b.last_page ? `Next: ${upNext(b)}` : b.last_page ? `Up to page ${b.last_page}${b.total_pages ? ` of ${b.total_pages}` : ""}` : b.status === "paused" ? "Here for its questions" : "Not started"}</span></Link>
              <select aria-label={`Where you are with ${b.title}`} value={b.status} onChange={(e) => { if (e.target.value === "remove") setLeaving(b.id); else void change(b, e.target.value as BookStatus); }}>
                {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}<option value="remove">Remove it…</option></select>
              {leaving === b.id && <div className="stack small" role="alert"><p>Its pages, ideas and questions go too. This can't be undone.</p>
                <button type="button" className="danger" disabled={busy} onClick={() => void remove(b)}>Remove it</button><button type="button" className="quiet" onClick={() => setLeaving(undefined)}>Keep it</button></div>}
            </li>
          ))}</ul></section>
      )}
      {waiting && waiting.length > 0 && <section className="section"><h2>Ready to read, right here</h2><p className="pencil">Complete works, free, in short parts. Nothing to photograph. Looking for something else? Add a book by its name.</p><Rail books={waiting} /></section>}
    </Page>
  );
}

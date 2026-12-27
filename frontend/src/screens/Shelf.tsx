import { useState } from "react";
import { Cover } from "../cover";
import { type Book, type BookStatus, type Lens, type Me, type NewBook, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { sittingAt } from "../lib/plan";
import { Link, go, smoothly } from "../lib/router";
import { Bones, Failure, Field, Icon, Meter, Page } from "../ui";
import { LanguagePicker } from "./Landing";
import { Rail } from "./Home";

const STATUS: Record<BookStatus, string> = { reading: "Reading", paused: "Paused", finished: "Finished", quit: "Let go" };
const LENSES: [Lens, string, string][] = [
  ["absorb", "To understand it", "Cogni looks for the main ideas."],
  ["hunt", "To answer a question", "Only what bears on your question counts."],
  ["story", "For the story", "What happened, to whom, and why."],
];

export function AddBook({ me, onAdded, onCancel }: { me: Me; onAdded: (b: Book) => void; onCancel?: () => void }) {
  const [book, setBook] = useState<NewBook>({ title: "", author: null, book_lang: me.speak_lang, lens: "absorb", hunt_question: null });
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

const nextFor = (b: Book) => b.library_slug ? `/read/${b.library_slug}/${b.last_page && b.last_page < b.total_pages! ? sittingAt(b.last_page + 1) : 1}` : `/check/${b.id}`;

export function Shelf({ me }: { me: Me }) {
  const { data: books, error, setData, reload } = useLoad(api.books);
  const { data: library } = useLoad(api.library);
  const [adding, setAdding] = useState(() => location.search === "?add");
  const { error: failed, run } = useAction();
  const change = (b: Book, status: BookStatus) => run(async () => { const now = await api.updateBook(b.id, { status }); setData(books!.map((x) => (x.id === b.id ? now : x))); });
  const waiting = library?.filter((l) => !books?.some((b) => b.library_slug === l.slug));
  const toggle = (on: boolean) => smoothly(() => setAdding(on));
  return (
    <Page title="Books">
      <Failure message={error ?? failed} retry={error ? reload : undefined} />
      {adding ? <AddBook me={me} onAdded={(b) => go(`/check/${b.id}`)} onCancel={() => toggle(false)} />
        : <div><button type="button" className="primary big" onClick={() => toggle(true)}><Icon name="plus" />Add my own book</button></div>}
      {!books && !error && <Bones label="Fetching your books." heights={["16rem"]} />}
      {books && books.length > 0 && (
        <section className="section"><h2>On your shelf</h2>
          <ul className="plank">{books.map((b) => (
            <li key={b.id} className="shelf-item">
              <Link to={nextFor(b)} className="book"><Cover title={b.title} author={b.author} slug={b.library_slug} /><strong>{b.title}</strong>
                {b.hunt_question && <span className="small pencil">Looking for: {b.hunt_question}</span>}
                {b.total_pages ? <Meter of={(b.last_page ?? 0) / b.total_pages} /> : null}
                <span className="small pencil num">{b.last_page ? `Up to page ${b.last_page}${b.total_pages ? ` of ${b.total_pages}` : ""}` : "Not started"}</span></Link>
              <select aria-label={`Where you are with ${b.title}`} value={b.status} onChange={(e) => void change(b, e.target.value as BookStatus)}>{Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
            </li>
          ))}</ul></section>
      )}
      {waiting && waiting.length > 0 && <section className="section"><h2>Ready to read, right here</h2><p className="pencil">Complete works, free, in short parts. Nothing to photograph: every page is already checked.</p><Rail books={waiting} /></section>}
    </Page>
  );
}

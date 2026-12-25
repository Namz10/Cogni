import { useState } from "react";
import { type Book, type BookStatus, type Lens, type Me, type NewBook, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Failure, Field, Page, Working } from "../ui";
import { LanguagePicker } from "./Landing";

const STATUS: Record<BookStatus, string> = { reading: "Reading", paused: "Paused", finished: "Finished", quit: "Let go" };
const LENSES: [Lens, string, string][] = [
  ["absorb", "To understand it", "Cogni looks for the main ideas."],
  ["hunt", "To answer a question", "Only what bears on your question counts."],
  ["story", "For the story", "What happened, to whom, and why."],
];

export function AddBook({ me, onAdded }: { me: Me; onAdded: () => void }) {
  const [book, setBook] = useState<NewBook>({ title: "", author: null, book_lang: me.speak_lang, lens: "absorb", hunt_question: null });
  const { busy, error, run } = useAction();
  const set = (changes: Partial<NewBook>) => setBook({ ...book, ...changes });
  return (
    <form className="stack wide" style={{ maxWidth: "34rem" }} onSubmit={(e) => { e.preventDefault(); void run(async () => { await api.addBook({ ...book, author: book.author || null, hunt_question: book.lens === "hunt" ? book.hunt_question : null }); onAdded(); }); }}>
      <Field label="Title"><input required maxLength={300} value={book.title} onChange={(e) => set({ title: e.target.value })} /></Field>
      <Field label="Author (optional)"><input maxLength={300} value={book.author ?? ""} onChange={(e) => set({ author: e.target.value })} /></Field>
      <Field label="The book is printed in" hint="It can differ from the language you speak."><LanguagePicker value={book.book_lang} onChange={(book_lang) => set({ book_lang })} /></Field>
      <fieldset className="field"><legend>Why are you reading it?</legend>
        <div className="choices">{LENSES.map(([lens, name]) => <label key={lens}><input type="radio" name="lens" checked={book.lens === lens} onChange={() => set({ lens })} />{name}</label>)}</div>
        <small className="hint">{LENSES.find(([l]) => l === book.lens)![2]}</small>
      </fieldset>
      {book.lens === "hunt" && <Field label="What question?"><input required maxLength={300} value={book.hunt_question ?? ""} onChange={(e) => set({ hunt_question: e.target.value })} /></Field>}
      <button className="primary" style={{ justifySelf: "start" }} disabled={busy}>{busy ? "Adding…" : "Add this book"}</button>
      <Failure message={error} />
    </form>
  );
}

export function Shelf({ me }: { me: Me }) {
  const { data: books, error, setData, reload } = useLoad(api.books);
  const [adding, setAdding] = useState(false);
  const { error: failed, run } = useAction();
  const change = (b: Book, status: BookStatus) => run(async () => { const now = await api.updateBook(b.id, { status }); setData(books!.map((x) => (x.id === b.id ? now : x))); });
  return (
    <Page title="Shelf">
      <Failure message={error ?? failed} retry={error ? reload : undefined} />
      {!books && !error && <Working>Fetching your books.</Working>}
      {books?.length === 0 && <p>No books yet. Add the one nearest to you.</p>}
      {books && books.length > 0 && (
        <ul className="lines">{books.map((b) => (
          <li key={b.id}><div className="head"><div><h2>{b.title}</h2><p className="pencil">{b.author}</p>{b.hunt_question && <p>Looking for: {b.hunt_question}</p>}</div>
            <select aria-label={`Where you are with ${b.title}`} style={{ width: "auto" }} value={b.status} onChange={(e) => void change(b, e.target.value as BookStatus)}>{Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div></li>
        ))}</ul>
      )}
      {adding || books?.length === 0 ? <AddBook me={me} onAdded={() => { setAdding(false); reload(); }} /> : books && <div><button type="button" onClick={() => setAdding(true)}>Add a book</button></div>}
    </Page>
  );
}

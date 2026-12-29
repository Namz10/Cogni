import { useRef, useState } from "react";
import { Cover } from "../cover";
import { type Book, type Me, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { nextPart } from "../lib/plan";
import { mayCall } from "../lib/push";
import { Link, go } from "../lib/router";
import { Steps } from "../session/Session";
import { Bones, Failure, Field, Icon, Page } from "../ui";
import { AddBook } from "./Shelf";

/** The first step of a check: which book. */
export function CheckWhich({ me }: { me: Me }) {
  const { data: books, error, reload } = useLoad(api.books);
  const { data: today } = useLoad(api.today);
  const [adding, setAdding] = useState(false);
  const open = today?.open_session, title = books?.find((b) => b.id === open?.book_id)?.title;
  const own = books?.filter((b) => !b.library_slug), here = books?.filter((b) => b.library_slug);
  const form = adding || (own?.length === 0 && !here?.length && !open);
  return (
    <Page title="Which book did you read?" before={<Steps at={0} />}>
      <Failure message={error} retry={reload} />
      {!books && !error && <Bones label="Fetching your books." heights={["5rem", "5rem"]} />}
      {open && title && <Link to={`/session/${open.id}`} className="card pickbook"><Cover title={title} slug={books?.find((b) => b.id === open.book_id)?.library_slug} small /><span><strong>Go on with your check</strong><br /><span className="pencil">{title}, pages {open.page_from} to {open.page_to}</span></span><Icon name="next" /></Link>}
      {own && own.length > 0 && <ul className="picks">{own.map((b) => (
        <li key={b.id}><Link to={`/check/${b.id}`} className="pickbook"><Cover title={b.title} small /><span><strong>{b.title}</strong><br /><span className="pencil small num">{b.last_page ? `Up to page ${b.last_page}` : "Not started"}</span></span><Icon name="next" /></Link></li>
      ))}</ul>}
      {books && (form ? <AddBook me={me} onAdded={(b) => go(`/check/${b.id}`)} onCancel={own?.length ? () => setAdding(false) : undefined} />
        : <div><button type="button" onClick={() => setAdding(true)}><Icon name="plus" />Another book</button></div>)}
      {!open && today?.unchecked && <Link to={`/after/${today.unchecked.id}`} className="card pickbook"><Icon name="book" /><span><strong>What you read last</strong><br /><span className="pencil">{books?.find((b) => b.id === today.unchecked!.book_id)?.title}, pages {today.unchecked.page_from} to {today.unchecked.page_to}</span></span><Icon name="next" /></Link>}
      {here && here.length > 0 && <section className="section"><h2>Reading it inside Cogni?</h2><p className="pencil">Cogni already has these pages. Read the next part, close the book, and choose Tembo.</p>
        <ul className="picks">{here.map((b) => <li key={b.id}><Link to={nextPart(b)} className="pickbook"><Cover title={b.title} slug={b.library_slug} small /><strong>{b.title}</strong><Icon name="next" /></Link></li>)}</ul></section>}
      {books?.length === 0 && <p className="pencil">No book with you? <Link to="/">Read one here</Link>, in parts of two or three minutes.</p>}
    </Page>
  );
}

/** Which pages of their own book. For a check, photos of them come next. Otherwise the reader chooses what to do with them. */
export function CheckPages({ id, demo, check = false }: { id: string; demo: boolean; check?: boolean }) {
  const top = check ? <Steps at={0} /> : <div><Link to="/" className="button quiet"><Icon name="back" />Home</Link></div>;
  const { data: books, error, reload } = useLoad(api.books);
  const book = books?.find((b) => b.id === id);
  if (!book) return <Page title="Which pages did you read?" before={top}><Failure message={error ?? (books ? "That book isn't on your shelf." : undefined)} retry={error ? reload : undefined} />{!books && !error && <Bones label="Opening your book." heights={["14rem"]} />}</Page>;
  return (
    <Page title="Which pages did you read?" before={top}>
      <p className="pencil"><cite>{book.title}</cite></p>
      <PageNumbers book={book} check={check} demo={demo} />
      <div><Link to={`/with/${id}`} className="button quiet">Not read them yet? Set a timer</Link></div>
    </Page>
  );
}

function PageNumbers({ book, check, demo }: { book: Book; check: boolean; demo: boolean }) {
  const [typed, setFrom] = useState<number>();
  const from = typed ?? (book.last_page ?? 0) + 1; // follows the shelf when a newer copy of it arrives
  const [to, setTo] = useState(NaN);
  const key = useRef("");
  const { busy, error, run } = useAction();
  return (
    <form className="field-card stack wide" onSubmit={(e) => {
      e.preventDefault();
      if (!demo) void mayCall(); // while the tap still counts
      key.current ||= crypto.randomUUID(); // the same tap, sent twice, logs once
      void run(async () => {
        if (to < from) throw new Error(`Page ${to} comes before page ${from}. Which page did you stop on?`);
        const { id } = await api.logPages(book.id, from, to, key.current);
        if (check) await api.check(id);
        go(`/${check ? "session" : "after"}/${id}`, { replace: true });
      });
    }}>
      <div className="row" style={{ alignItems: "end" }}>
        <Field label="From page"><input className="pages" type="number" inputMode="numeric" required min={1} max={20000} value={from || ""} onChange={(e) => { key.current = ""; setFrom(e.target.valueAsNumber); }} /></Field>
        <Field label="To page"><input className="pages" type="number" inputMode="numeric" autoFocus required min={1} max={20000} value={to || ""} onChange={(e) => { key.current = ""; setTo(e.target.valueAsNumber); }} /></Field>
      </div>
      {to - from >= 100 && <p role="status"><strong>That's {to - from + 1} pages.</strong> Check the numbers before you go on.</p>}
      <p className="small">They count towards your day as soon as you go on.</p>
      <Failure message={error} />
      <button className="primary big" style={{ justifySelf: "start" }} disabled={busy}>{busy ? "Saving…" : to - from >= 100 ? `Yes, ${to - from + 1} pages` : "Next"}</button>
    </form>
  );
}

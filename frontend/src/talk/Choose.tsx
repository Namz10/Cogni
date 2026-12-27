import { useState } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Link, go } from "../lib/router";
import { Bones, Failure, Field, Icon, Page, day, plural } from "../ui";

/** What to talk about: a book from the shelf, any other title, or a talk that was left open. */
export function Choose() {
  const { data: books, error, reload } = useLoad(api.books);
  const { data: talks } = useLoad(api.talks);
  const [title, setTitle] = useState("");
  const { busy, error: failed, run } = useAction();
  const start = (about: { book_id: string } | { title: string }) => run(async () => go(`/talk/${(await api.startTalk(about)).id}`));
  return (
    <Page title="Talk to Axo" before={<div><Link to="/" className="button quiet"><Icon name="back" />Home</Link></div>}>
      <section className="field-card meet">
        <Axo mood="hello" size={150} />
        <p className="reading">Axo is a curious friend who has never read your book. Explain it, get asked questions, see it from another side. Nothing is checked.</p>
      </section>
      <Failure message={error ?? failed} retry={error ? reload : undefined} />
      <section className="section"><h2>What have you been reading?</h2>
        {!books && !error && <Bones label="Fetching your books." heights={["5rem"]} />}
        {books && books.length > 0 && (
          <ul className="picks">{books.map((b) => (
            <li key={b.id}><button type="button" className="pickbook" disabled={busy} onClick={() => start({ book_id: b.id })}><Cover title={b.title} slug={b.library_slug} small /><strong>{b.title}</strong><Icon name="next" /></button></li>
          ))}</ul>
        )}
        <form className="card stack wide" onSubmit={(e) => { e.preventDefault(); void start({ title }); }}>
          <Field label={books?.length ? "Or any other book or story" : "The name of the book or story"}><input required maxLength={300} value={title} onChange={(e) => setTitle(e.target.value)} /></Field>
          <button className="primary big" style={{ justifySelf: "start" }} disabled={busy || !title.trim()}>{busy ? "One moment…" : "Talk about it"}</button>
        </form>
      </section>
      {talks && talks.length > 0 && (
        <section className="section"><h2>Carry on a talk</h2>
          <ul className="lines card">{talks.map((t) => (
            <li key={t.id}><Link to={`/talk/${t.id}`}><strong>{t.title}</strong></Link><span className="last-said">{t.last_said}</span><span className="pencil small">{day(t.updated_at)}, {plural(t.turns, "turn")}</span></li>
          ))}</ul></section>
      )}
    </Page>
  );
}

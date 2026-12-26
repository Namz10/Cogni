import { useDeferredValue, useState } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { BASE, type VaultIdea, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Link } from "../lib/router";
import { Bones, Confirm, Failure, Field, Page, Quote, Verdict, day, plural } from "../ui";

export function Vault() {
  const { data: ideas, error, setData, reload } = useLoad(api.vault);
  const [search, setSearch] = useState("");
  const [book, setBook] = useState("");
  const wanted = useDeferredValue(search.trim().toLocaleLowerCase());
  const books = [...new Map(ideas?.map((i) => [i.book_id, i.book_title]))];
  const shown = ideas?.filter((i) => (!book || i.book_id === book) && (!wanted || [i.text, i.text_local, i.quote].some((t) => t?.toLocaleLowerCase().includes(wanted))));
  return (
    <Page title="Kept">
      <Failure message={error} retry={reload} />
      {!ideas && !error && <Bones label="Opening what you kept." heights={["3rem", "10rem", "12rem"]} />}
      {ideas?.length === 0 && (
        <section className="field-card finished"><Axo mood="curious" size={180} /><h2>Nothing here yet</h2>
          <p>Every idea you keep lands here, with the sentence from the page that proves it.</p><Link to="/" className="button primary big">Read for two minutes</Link></section>
      )}
      {ideas && ideas.length > 0 && <>
        <div className="row" style={{ alignItems: "end" }}>
          <div style={{ flex: "1 1 14rem" }}><Field label="Search ideas and quotes"><input type="search" value={search} onChange={(e) => setSearch(e.target.value)} /></Field></div>
          {books.length > 1 && <Field label="Book"><select value={book} onChange={(e) => setBook(e.target.value)}><option value="">All books</option>{books.map(([id, title]) => <option key={id} value={id}>{title}</option>)}</select></Field>}
        </div>
        <div className="head" style={{ alignItems: "center" }}><p className="pencil" role="status">{shown!.length === ideas.length ? plural(ideas.length, "idea") : `${shown!.length} of ${plural(ideas.length, "idea")}`}</p><a className="button quiet" href={`${BASE}/export.md`} download="cogni.md">Export as Markdown</a></div>
        <ul className="ideas">{shown!.map((i) => <Idea key={i.id} idea={i} onChange={(now) => setData(ideas.flatMap((x) => (x.id !== i.id ? [x] : now ? [now] : [])))} />)}</ul>
      </>}
    </Page>
  );
}

function Idea({ idea, onChange }: { idea: VaultIdea; onChange: (now: VaultIdea | null) => void }) {
  const [text, setText] = useState<string>();
  const { busy, error, run } = useAction();
  return (
    <li className="card">
      <div className="from"><Cover title={idea.book_title} small /><div><strong>{idea.book_title}</strong><p className="pencil small">{day(idea.local_day)}{idea.origin === "own_words" && ", your own words"}</p></div></div>
      {text === undefined ? <p className="reading">{idea.text_local ?? idea.text}</p> : (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onChange(await api.changeIdea(idea.id, { text })); setText(undefined); }); }}>
          <Field label="In your own words" hint={idea.quote ? "The quote still has to back it up." : undefined}><textarea required minLength={10} maxLength={300} rows={2} style={{ minHeight: "4rem" }} value={text} onChange={(e) => setText(e.target.value)} /></Field>
          <div className="row"><button className="primary" disabled={busy}>{busy ? "Checking…" : "Save"}</button><button type="button" className="quiet" onClick={() => setText(undefined)}>Cancel</button></div>
        </form>
      )}
      {idea.quote && <Quote text={idea.quote} page={idea.page_no} />}
      <div className="row small">
        {idea.last_label && <Verdict label={idea.last_label} />}
        {idea.in_queue && idea.due_at && <span className="pencil">Back on {day(idea.due_at)}</span>}
      </div>
      <details>
        <summary className="small pencil">Change</summary>
        <div className="row" style={{ paddingLeft: "0.625rem" }}>
          <button type="button" className="quiet" disabled={busy} onClick={() => run(async () => onChange(await api.changeIdea(idea.id, { in_queue: !idea.in_queue })))}>{idea.in_queue ? "Stop asking me" : "Ask me about this"}</button>
          {text === undefined && <button type="button" className="quiet" onClick={() => setText(idea.text)}>Reword</button>}
          <Confirm label="Delete" sure="Delete this idea" busy={busy} onConfirm={() => run(async () => { await api.deleteIdea(idea.id); onChange(null); })} />
        </div>
      </details>
      <Failure message={error} />
    </li>
  );
}

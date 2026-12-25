import { useDeferredValue, useState } from "react";
import { BASE, type VaultIdea, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Confirm, Failure, Field, Page, Quote, Verdict, Working, day, plural } from "../ui";

export function Vault() {
  const { data: ideas, error, setData, reload } = useLoad(api.vault);
  const [search, setSearch] = useState("");
  const [book, setBook] = useState("");
  const wanted = useDeferredValue(search.trim().toLocaleLowerCase());
  const books = [...new Map(ideas?.map((i) => [i.book_id, i.book_title]))];
  const shown = ideas?.filter((i) => (!book || i.book_id === book) && (!wanted || [i.text, i.text_local, i.quote].some((t) => t?.toLocaleLowerCase().includes(wanted))));
  return (
    <Page title="Vault">
      <Failure message={error} retry={reload} />
      {!ideas && !error && <Working>Opening the Vault.</Working>}
      {ideas?.length === 0 && <p>Empty so far. Ideas land here when Cogni can prove them with a quote from your pages.</p>}
      {ideas && ideas.length > 0 && <>
        <div className="row" style={{ alignItems: "end" }}>
          <div style={{ flex: "1 1 16rem" }}><Field label="Search ideas and quotes"><input type="search" value={search} onChange={(e) => setSearch(e.target.value)} /></Field></div>
          {books.length > 1 && <Field label="Book"><select value={book} onChange={(e) => setBook(e.target.value)}><option value="">All books</option>{books.map(([id, title]) => <option key={id} value={id}>{title}</option>)}</select></Field>}
          <a className="button" href={`${BASE}/export.md`} download="cogni.md">Export as Markdown</a>
        </div>
        <p className="pencil small" role="status">{shown!.length === ideas.length ? plural(ideas.length, "idea") : `${shown!.length} of ${plural(ideas.length, "idea")}`}</p>
        <ul className="lines">{shown!.map((i) => <Idea key={i.id} idea={i} onChange={(now) => setData(ideas.flatMap((x) => (x.id !== i.id ? [x] : now ? [now] : [])))} />)}</ul>
      </>}
    </Page>
  );
}

function Idea({ idea, onChange }: { idea: VaultIdea; onChange: (now: VaultIdea | null) => void }) {
  const [text, setText] = useState<string>();
  const { busy, error, run } = useAction();
  return (
    <li style={{ gap: "0.75rem" }}>
      {text === undefined ? <p className="reading">{idea.text_local ?? idea.text}</p> : (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onChange(await api.changeIdea(idea.id, { text })); setText(undefined); }); }}>
          <Field label="In your own words" hint={idea.quote ? "The quote still has to back it up." : undefined}><textarea required minLength={10} maxLength={300} rows={2} style={{ minHeight: "4rem" }} value={text} onChange={(e) => setText(e.target.value)} /></Field>
          <div className="row"><button className="primary" disabled={busy}>{busy ? "Checking…" : "Save"}</button><button type="button" className="quiet" onClick={() => setText(undefined)}>Cancel</button></div>
        </form>
      )}
      {idea.quote && <Quote text={idea.quote} page={idea.page_no} />}
      <div className="row small">
        {idea.last_label && <Verdict label={idea.last_label} />}
        <span className="pencil">{idea.book_title}, {day(idea.local_day)}{idea.origin === "own_words" && ", your own words"}{idea.in_queue && idea.due_at && `. Back on ${day(idea.due_at)}`}</span>
      </div>
      <div className="row small">
        <button type="button" className="quiet" disabled={busy} onClick={() => run(async () => onChange(await api.changeIdea(idea.id, { in_queue: !idea.in_queue })))}>{idea.in_queue ? "Stop asking me" : "Ask me about this"}</button>
        {text === undefined && <button type="button" className="quiet" onClick={() => setText(idea.text)}>Reword</button>}
        <Confirm label="Delete" sure="Delete this idea" busy={busy} onConfirm={() => run(async () => { await api.deleteIdea(idea.id); onChange(null); })} />
      </div>
      <Failure message={error} />
    </li>
  );
}

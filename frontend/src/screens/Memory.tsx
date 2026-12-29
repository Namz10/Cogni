import { useDeferredValue, useEffect, useRef, useState } from "react";
import { Cover } from "../cover";
import { Tembo } from "../tembo";
import { ApiError, BASE, type DueReview, type Label, type Me, type Reviewed, type SelfRating, type VaultIdea, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Link, smoothly } from "../lib/router";
import { Dictate } from "../session/Recorder";
import { Bones, Confirm, Failure, Field, Page, Quote, Verdict, day, plural } from "../ui";

const RATINGS: [SelfRating, string][] = [["forgot", "It was gone"], ["partly", "Some of it"], ["kept", "I had it"]];
const STUCK = new Set<Label>(["recalled", "recalled_after_cue", "partial"]);
type Kind = "yours" | "gone" | "unsure";
/** Something the reader said themselves was theirs from the start. What was never judged, or couldn't be, hasn't slipped away: nobody knows. */
const kindOf = (i: VaultIdea): Kind => (i.origin === "own_words" ? "yours" : i.last_label === null || i.last_label === "unsure" ? "unsure" : STUCK.has(i.last_label) ? "yours" : "gone");
const GROUPS: [Kind, string, string?][] = [["yours", "Yours now"], ["gone", "Slipped away", "You can try these before you look."], ["unsure", "Not sure yet", "Tembo couldn't tell whether you had these."]];

const isDue = (i: VaultIdea) => i.in_queue && i.due_at !== null && new Date(i.due_at) <= new Date(); // its question may be on this very page

/** What Tembo keeps: today's questions, then what stuck and what slipped away, book by book. */
export function Memory({ me, onDue }: { me?: Me; onDue?: (n: number) => void }) {
  const { data: ideas, error, setData, reload } = useLoad(api.vault);
  const [search, setSearch] = useState("");
  const wanted = useDeferredValue(search.trim().toLocaleLowerCase());
  const shown = ideas?.filter((i) => !wanted || [i.text, i.text_local, i.quote, i.cue, i.book_title].some((t) => t?.toLocaleLowerCase().includes(wanted)));
  const books = [...new Set(shown?.map((i) => i.book_id))].map((id) => shown!.filter((i) => i.book_id === id));
  const change = (id: string, now: VaultIdea | null) => setData(ideas!.flatMap((i) => (i.id === id ? (now ? [now] : []) : [i])));
  const count = (kind: Kind) => ideas!.filter((i) => kindOf(i) === kind).length;
  return (
    <Page title="Memory">
      {me && <Today me={me} onDue={onDue} hasIdeas={!!ideas?.length} onAnswered={reload} />}
      <Failure message={error} retry={reload} />
      {!ideas && !error && <Bones label="Asking Tembo what stuck." heights={["3rem", "10rem", "12rem"]} />}
      {ideas && ideas.length > 0 && <>
        <div className="tally"><p><b>{count("yours")}</b> yours now</p>{count("gone") > 0 && <p><b>{count("gone")}</b> slipped away{ideas.some((i) => kindOf(i) === "gone" && i.in_queue) && ", and coming back"}</p>}{count("unsure") > 0 && <p><b>{count("unsure")}</b> not sure yet</p>}</div>
        <Field label="Search your ideas"><input type="search" value={search} onChange={(e) => setSearch(e.target.value)} /></Field>
        {wanted && <p className="pencil small num" role="status">{shown!.length ? `${shown!.length} of ${plural(ideas.length, "idea")}` : "Nothing here has those words. Try one from the book, or its title."}</p>}
        {books.map((all) => <Book key={all[0]!.book_id} ideas={all} found={!!wanted} onChange={change} />)}
        <div><a className="button" href={`${BASE}/export.md`} download>Take your Memory with you (Markdown)</a></div>
      </>}
    </Page>
  );
}

function Book({ ideas, found, onChange }: { ideas: VaultIdea[]; found: boolean; onChange: (id: string, now: VaultIdea | null) => void }) {
  const title = ideas[0]!.book_title;
  return (
    <section className="section remembered" aria-label={title}>
      <div className="from"><Cover title={title} small /><h2>{title}</h2></div>
      {GROUPS.map(([kind, name, about]) => {
        const here = ideas.filter((i) => kindOf(i) === kind).sort((a, b) => (a.page_no ?? 0) - (b.page_no ?? 0)); // in the order of the story
        return here.length > 0 && <div key={kind} className="section"><div><h3>{name} <span className="pencil num">{here.length}</span></h3>{about && <p className="pencil small">{about}</p>}</div>
          <ul className="ideas">{here.map((i) => <Idea key={`${i.id}${found}`} idea={i} hidden={!found && (kind !== "yours" || isDue(i))} onChange={(now) => onChange(i.id, now)} />)}</ul></div>;
      })}
    </section>
  );
}

function Idea({ idea, hidden = false, onChange }: { idea: VaultIdea; hidden?: boolean; onChange: (now: VaultIdea | null) => void }) {
  const [text, setText] = useState<string>();
  const [open, setOpen] = useState(!hidden);
  const { busy, error, run } = useAction();
  const look = `card ${{ yours: "yours", gone: "slipped", unsure: "" }[kindOf(idea)]}`;
  const back = idea.in_queue && idea.due_at && <span className="pencil">{isDue(idea) ? "Tembo will ask soon" : `Tembo asks on ${day(idea.due_at)}`}</span>
    || !idea.in_queue && idea.origin !== "own_words" && <span className="pencil">Tembo doesn't ask about this one</span>;
  if (!open) return (
    <li className={look}><p className="cue">{idea.cue}</p>
      <div className="row small"><button type="button" className="quiet" onClick={() => setOpen(true)}>Show me</button>{back}</div></li>
  );
  return (
    <li className={look}>
      {hidden && <p className="cue">{idea.cue}</p>}
      {text === undefined ? <p className="reading">{idea.text_local ?? idea.text}</p> : (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onChange(await api.changeIdea(idea.id, { text })); setText(undefined); }); }}>
          <Field label="In your own words" hint={idea.quote ? "The line from the book still has to back it up." : undefined}><textarea required minLength={10} maxLength={300} rows={2} style={{ minHeight: "4rem" }} value={text} onChange={(e) => setText(e.target.value)} /></Field>
          <div className="row"><button className="primary" disabled={busy}>{busy ? "Checking…" : "Save"}</button><button type="button" className="quiet" onClick={() => setText(undefined)}>Cancel</button></div>
        </form>
      )}
      {idea.quote && <Quote text={idea.quote} page={idea.page_no} />}
      <div className="row small">
        {idea.last_label === "partial" && <Verdict label="partial" />}
        {idea.origin === "own_words" && <span className="pencil">Your own words, {day(idea.local_day)}</span>}
        {back}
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

function Today({ me, onDue, hasIdeas, onAnswered }: { me: Me; onDue?: (n: number) => void; hasIdeas: boolean; onAnswered: () => void }) {
  const { data, error, reload } = useLoad(api.due);
  const [due, setDue] = useState<DueReview[]>(); // the list as it was at the start, so a refresh doesn't move the cards
  const [at, setAt] = useState(0);
  useEffect(() => { if (data && !at) setDue(data); }, [data, at]);
  const left = due ? due.length - at : undefined;
  useEffect(() => { if (left !== undefined) onDue?.(left); }, [left, onDue]);
  const now = due?.[at];
  if (!due) return error ? <Failure message={error} retry={reload} /> : <Bones label="Seeing what Tembo wants to ask." heights={["14rem"]} />;
  if (now) return (
    <section className="section" aria-label="Today's questions">
      <div className="dots-row" role="img" aria-label={`${at + 1} of ${due.length}`}>{due.map((d, i) => <i key={d.idea_id} className={i < at ? "done" : i === at ? "now" : ""} />)}</div>
      <Card key={now.idea_id} idea={now} lang={me.speak_lang} onNext={() => { onAnswered(); smoothly(() => setAt(at + 1)); }} last={at + 1 === due.length} />
    </section>
  );
  return (
    <section className="solid of-tembo meet">
      <Tembo mind={at ? "proud" : "hello"} size={130} />
      <div className="stack">
        <h2>{at ? `${plural(at, "question")} answered` : hasIdeas ? "No questions today" : "Tembo has nothing to remember yet"}</h2>
        <p>{at ? "That's all for now. The rest come back before they fade." : hasIdeas ? "What slipped away comes back here as a question, just before you'd forget it." : "Read something, tell Tembo what you remember, and it lands here: what stuck, and what to try again."}</p>
        {!hasIdeas && <Link to="/" className="button primary big">Read for two minutes</Link>}
      </div>
    </section>
  );
}

function Card({ idea, lang, onNext, last }: { idea: DueReview; lang: string; onNext: () => void; last: boolean }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState<Reviewed>();
  const [mine, setMine] = useState(false); // the reader has said how it went, and that is that
  const key = useRef(crypto.randomUUID());
  const { busy, error, run } = useAction();
  const send = (answer: { text?: string; self_rating?: SelfRating }) => run(async () => {
    try {
      setResult(await api.review(idea.idea_id, answer, key.current));
    } catch (e) {
      if (e instanceof ApiError && e.code === "not_due") return onNext(); // answered on another device meanwhile
      throw e;
    }
  });
  return (
    <div className="solid of-tembo recall">
      <div className="asks"><Tembo mind={busy ? "thinking" : result?.label === "recalled" ? "proud" : result ? "hello" : "listening"} size={96} />
        <div><p className="when">Tembo asks, from <cite>{idea.book_title}</cite></p><h2>{idea.question}</h2></div></div>
      {!result ? (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void send({ text }); }}>
          <label className="field"><span>What do you remember?</span><textarea required maxLength={2000} rows={3} style={{ minHeight: "5rem" }} value={text} onChange={(e) => setText(e.target.value)} /></label>
          <div className="row"><button className="primary big" disabled={busy || !text.trim()}>{busy ? "Checking…" : "Check it"}</button>
            <Dictate disabled={busy} onText={(t) => setText((now) => (now ? `${now} ${t}` : t))} />
            <button type="button" className="quiet" style={{ marginInline: 0 }} disabled={busy} onClick={() => send({})}>Show me instead</button></div>
        </form>
      ) : (
        <div className="card stack wide reveal" aria-live="polite">
          {result.label && <div><Verdict label={result.label} /></div>}
          {text && <p className="pencil">You said: {text}</p>}
          <p className="reading" lang={result.text_local ? lang : "en"}>{result.text_local ?? result.text}</p>
          {result.quote && <Quote text={result.quote} page={result.page_no} />}
          {result.needs_self_rating ? <>
            <p>{result.label === "unsure" ? "Tembo can't tell from your answer. You decide: how much did you have?" : "How much of it did you have?"}</p>
            <div className="choices">{RATINGS.map(([r, name]) => <button key={r} type="button" disabled={busy} onClick={() => { setMine(true); void send({ self_rating: r }); }}>{name}</button>)}</div>
          </> : <>
            {text && !mine && <details><summary className="small pencil">Tembo is wrong</summary>
              <div className="choices" role="group" aria-label="What is right?">{RATINGS.map(([r, name]) => <button key={r} type="button" disabled={busy} onClick={() => { setMine(true); void send({ self_rating: r }); }}>{name}</button>)}</div></details>}
            {result.next_due_at && <p className="pencil">You'll meet it again on {day(result.next_due_at)}.</p>}
            <div><button type="button" className="primary big" autoFocus onClick={onNext}>{last ? "Finish" : "Next one"}</button></div>
          </>}
        </div>
      )}
      <Failure message={error} />
    </div>
  );
}

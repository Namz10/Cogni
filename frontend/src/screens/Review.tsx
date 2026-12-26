import { useEffect, useRef, useState } from "react";
import { Axo } from "../axo";
import { type DueReview, type Me, type Reviewed, type SelfRating, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Link, smoothly } from "../lib/router";
import { Dictate } from "../session/Recorder";
import { Bones, Failure, Page, Quote, Verdict, day, plural } from "../ui";

const RATINGS: [SelfRating, string][] = [["forgot", "It was gone"], ["partly", "Some of it"], ["kept", "I had it"]];

export function Review({ me, onDue }: { me: Me; onDue: (n: number) => void }) {
  const { data, error, reload } = useLoad(api.due);
  const [due, setDue] = useState<DueReview[]>(); // the list as it was at the start, so a refresh doesn't move the cards
  const [at, setAt] = useState(0);
  useEffect(() => { if (data && !at) setDue(data); }, [data, at]);
  const left = due ? due.length - at : undefined;
  useEffect(() => { if (left !== undefined) onDue(left); }, [left, onDue]);
  const now = due?.[at];
  return (
    <Page title="Review">
      <Failure message={error} retry={reload} />
      {!due && !error && <Bones label="Seeing what's due." heights={["18rem"]} />}
      {due && !now && (
        <section className="field-card finished"><Axo mood={at ? "happy" : "asleep"} size={190} />
          <h2>{at ? `${plural(at, "idea")} still with you` : "Nothing to wake up"}</h2>
          <p>{at ? "That's all for today. They'll be back before they fade." : "Ideas come back here a day or more after you meet them."}</p>
          <Link to="/" className="button primary big">{at ? "Back to Today" : "Read something"}</Link></section>
      )}
      {due && now && <>
        <div className="dots-row" role="img" aria-label={`${at + 1} of ${due.length}`}>{due.map((d, i) => <i key={d.idea_id} className={i < at ? "done" : i === at ? "now" : ""} />)}</div>
        <Card key={now.idea_id} idea={now} lang={me.speak_lang} onNext={() => smoothly(() => setAt(at + 1))} last={at + 1 === due.length} />
      </>}
    </Page>
  );
}

function Card({ idea, lang, onNext, last }: { idea: DueReview; lang: string; onNext: () => void; last: boolean }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState<Reviewed>();
  const key = useRef(crypto.randomUUID());
  const { busy, error, run } = useAction();
  const send = (answer: { text?: string; self_rating?: SelfRating }) => run(async () => setResult(await api.review(idea.idea_id, answer, key.current)));
  return (
    <section className="field-card recall">
      <p className="small">From <cite>{idea.book_title}</cite></p>
      <h2>{idea.question}</h2>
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
            <p>{result.label === "unsure" ? "Cogni can't tell from your answer. You decide: how much did you have?" : "How much of it did you have?"}</p>
            <div className="choices">{RATINGS.map(([r, name]) => <button key={r} type="button" disabled={busy} onClick={() => send({ self_rating: r })}>{name}</button>)}</div>
          </> : <>
            {result.next_due_at && <p className="pencil">You'll meet it again on {day(result.next_due_at)}.</p>}
            <div><button type="button" className="primary big" autoFocus onClick={onNext}>{last ? "Finish" : "Next one"}</button></div>
          </>}
        </div>
      )}
      <Failure message={error} />
    </section>
  );
}

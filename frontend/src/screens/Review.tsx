import { useEffect, useRef, useState } from "react";
import { type DueReview, type Me, type Reviewed, type SelfRating, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Link } from "../lib/router";
import { Dictate } from "../session/Recorder";
import { Failure, Page, Quote, Verdict, Working, day, plural } from "../ui";

const RATINGS: [SelfRating, string][] = [["forgot", "It was gone"], ["partly", "Some of it"], ["kept", "I had it"]];

export function Review({ me, onDue }: { me: Me; onDue: (n: number) => void }) {
  const { data: due, error, reload } = useLoad(api.due);
  const [at, setAt] = useState(0);
  const left = due ? due.length - at : undefined;
  useEffect(() => { if (left !== undefined) onDue(left); }, [left, onDue]);
  const now = due?.[at];
  return (
    <Page title="Review">
      <Failure message={error} retry={reload} />
      {!due && !error && <Working>Seeing what's due.</Working>}
      {due && !now && <div className="stack"><p className="reading">{at ? `${plural(at, "idea")} met again. That's all for today.` : "Nothing is due. Ideas come back here a day or more after you meet them."}</p><Link to="/" className="button">Back to Today</Link></div>}
      {due && now && <>
        <p className="pencil num">{at + 1} of {due.length}, from <cite>{now.book_title}</cite></p>
        <Card key={now.idea_id} idea={now} lang={me.speak_lang} onNext={() => setAt(at + 1)} last={at + 1 === due.length} />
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
    <section className="stack wide">
      <h2 style={{ fontSize: "1.75rem", maxWidth: "32ch" }}>{idea.question}</h2>
      {!result ? (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void send({ text }); }}>
          <label className="field"><span>Your answer, from memory</span><textarea required maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} /></label>
          <div className="row"><button className="primary" disabled={busy || !text.trim()}>{busy ? "Checking…" : "Check it"}</button>
            <Dictate disabled={busy} onText={(t) => setText((now) => (now ? `${now} ${t}` : t))} />
            <button type="button" className="quiet" disabled={busy} onClick={() => send({})}>Show me instead</button></div>
        </form>
      ) : (
        <div className="stack wide" aria-live="polite">
          {text && <p className="pencil">You said: {text}</p>}
          {result.label && <Verdict label={result.label} />}
          <p className="reading" lang={result.text_local ? lang : "en"}>{result.text_local ?? result.text}</p>
          {result.quote && <Quote text={result.quote} page={result.page_no} />}
          {result.needs_self_rating ? <>
            <p>{result.label === "unsure" ? "Cogni can't tell from your answer. You decide: how much did you have?" : "How much of it did you have?"}</p>
            <div className="choices">{RATINGS.map(([r, name]) => <button key={r} type="button" disabled={busy} onClick={() => send({ self_rating: r })}>{name}</button>)}</div>
          </> : <>
            {result.next_due_at && <p className="pencil">You'll meet it again on {day(result.next_due_at)}.</p>}
            <div><button type="button" className="primary" autoFocus onClick={onNext}>{last ? "Finish" : "Next one"}</button></div>
          </>}
        </div>
      )}
      <Failure message={error} />
    </section>
  );
}

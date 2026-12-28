import { useEffect, useRef, useState } from "react";
import { Lumen } from "../lumen";
import { BASE, type Doubt, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Dictate } from "../session/Recorder";
import { Failure, Icon, Listen, Quote, Room, Working } from "../ui";

export interface Place { sitting: number; spot: [number, number]; read_to?: [number, number] }
const STARTS = [["What does it mean?", "What does this mean: "], ["Did I get it right?", "Did I read this right? I think "], ["Who was that?", "Who is "], ["Say it simply", "Say this simply: "]] as const;

/** One doubt and its answer. Not a chat: the next question starts fresh. */
export function AskBox({ book, place, start = "", onNext }: { book: () => Promise<string>; place?: Place; start?: string; onNext?: () => void }) {
  const [text, setText] = useState(start);
  const [answers, setAnswers] = useState<Doubt[]>([]); // the first, then simpler ones
  const { busy, error, run } = useAction();
  const box = useRef<HTMLTextAreaElement>(null);
  const answer = answers.at(-1);
  useEffect(() => { if (start) setText(start); }, [start]);
  const ask = () => run(async () => setAnswers([await api.ask(await book(), text.trim(), place)]));
  const begin = (words: string) => { setText(words); box.current?.focus(); };
  if (answer) {
    return (
      <div className="stack wide">
        <Answer key={answer.id} doubt={answer} fresh />
        {busy && <Working>Finding simpler words</Working>}
        <Failure message={error} />
        <div className="row">
          <Listen src={`${BASE}/doubts/${answer.id}/audio`} label="Hear it" />
          {answer.found && answers.length < 3 && <button type="button" disabled={busy} onClick={() => run(async () => setAnswers([...answers, await api.simpler(answer.id)]))}>Even simpler</button>}
          <button type="button" className="quiet" disabled={busy} onClick={() => { setText(""); setAnswers([]); onNext?.(); }}>Ask something else</button>
        </div>
      </div>
    );
  }
  return (
    <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void ask(); }}>
      <label className="field"><span>What are you stuck on?</span>
        <textarea ref={box} lang="" required minLength={2} maxLength={800} rows={2} value={text} disabled={busy} placeholder="In any language, or two at once" onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && text.trim().length > 1) { e.preventDefault(); void ask(); } }} /><Room text={text} max={800} /></label>
      {!text && <ul className="row starts" aria-label="Ways to start">{STARTS.map(([name, words]) => <li key={name}><button type="button" onClick={() => begin(words)}>{name}</button></li>)}</ul>}
      {busy ? <div className="working" role="status"><Lumen glow="looking" size={64} /><p>Looking at the pages you've read</p></div> : (
        <div className="row">
          <button className="primary big" disabled={text.trim().length < 2}>Ask Lumen</button>
          <Dictate listen={async (clip) => api.hearDoubt(await book(), clip, place)} onText={(t) => setText((now) => (now ? `${now.trimEnd()} ${t}` : t))} />
        </div>
      )}
      <Failure message={error} />
    </form>
  );
}

export function Answer({ doubt: d, fresh = false }: { doubt: Doubt; fresh?: boolean }) {
  return (
    <div className="answer" role={fresh ? "status" : undefined}>
      {fresh && <><Lumen glow={d.found ? "lit" : "dim"} size={72} /><p className="pencil small">You asked: {d.question}</p></>}
      <p className="told">{d.answer}</p>
      {d.quote && <Quote text={d.quote} page={d.page_no} />}
    </div>
  );
}

/** What was asked before, about this book. */
export function Before({ doubts, onChange }: { doubts: Doubt[]; onChange: () => void }) {
  const { busy, error, run } = useAction();
  if (!doubts.length) return null;
  return (
    <section className="section"><h2>You asked before</h2><Failure message={error} />
      <ul className="card asked">{doubts.map((d) => (
        <li key={d.id}><details><summary>{d.question}</summary>
          <div className="stack wide"><Answer doubt={d} /><div className="row"><Listen src={`${BASE}/doubts/${d.id}/audio`} label="Hear it" />
            <button type="button" className="quiet" disabled={busy} onClick={() => run(async () => { await api.forgetDoubt(d.id); onChange(); })}><Icon name="close" />Remove</button></div></div></details></li>
      ))}</ul></section>
  );
}

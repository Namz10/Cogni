import { useEffect, useRef, useState } from "react";
import { Axo } from "../axo";
import { type Book, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Link, go, smoothly } from "../lib/router";
import { Bones, Failure, Field, Icon, Page } from "../ui";
import { clock } from "../session/Recorder";

const LENGTHS = [5, 10, 20];
const ROUND = 2 * Math.PI * 90;
interface Started { book: string; at: number; minutes: number }
const KEY = "cogni-reading"; // in the tab, so a refresh or a locked phone doesn't lose the time

const saved = (book: string): Started | undefined => {
  try { const s = JSON.parse(sessionStorage.getItem(KEY) ?? "null") as Started | null; return s?.book === book ? s : undefined; } catch { return undefined; }
};

/** Company while the reader is in their own book, and then the page numbers. */
export function Companion({ id }: { id: string }) {
  const { data: books, error, reload } = useLoad(api.books);
  const [started, setStarted] = useState(() => saved(id));
  const [logging, setLogging] = useState(() => location.search === "?log");
  const book = books?.find((b) => b.id === id);
  const begin = (minutes: number) => { const s = { book: id, at: Date.now(), minutes }; sessionStorage.setItem(KEY, JSON.stringify(s)); smoothly(() => setStarted(s)); };
  const stop = () => { sessionStorage.removeItem(KEY); smoothly(() => { setLogging(true); setStarted(undefined); }); };
  const back = <div><Link to="/" className="button quiet"><Icon name="back" />Today</Link></div>;
  if (!book) return <Page title="Your book" before={back}><Failure message={error ?? (books ? "That book isn't on your shelf." : undefined)} retry={error ? reload : undefined} />{!books && !error && <Bones label="Opening your book." heights={["20rem"]} />}</Page>;
  return (
    <Page key={logging ? "log" : "read"} title={logging ? "How far did you get?" : started ? "Reading" : "How long have you got?"} before={back}>
      <p className="pencil"><cite>{book.title}</cite>{book.last_page && !logging && `, from page ${book.last_page + 1}`}</p>
      {logging ? <Pages book={book} /> : started ? <Timer s={started} onStop={stop} /> : (
        <section className="field-card companion">
          <Axo mood="reading" size={190} />
          <p>Pick up your book. Axo will read next to you, quietly.</p>
          <div className="row" style={{ justifyContent: "center" }}>{LENGTHS.map((m) => <button key={m} type="button" className={m === 5 ? "primary big" : "big"} onClick={() => begin(m)}>{m} min</button>)}<button type="button" className="big" onClick={() => begin(0)}>No limit</button></div>
          <button type="button" className="quiet" onClick={() => smoothly(() => setLogging(true))}>I already read</button>
        </section>
      )}
    </Page>
  );
}

function Timer({ s, onStop }: { s: Started; onStop: () => void }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, []);
  const passed = Math.max(0, Math.floor((now - s.at) / 1000));
  const whole = s.minutes * 60;
  const done = whole > 0 && passed >= whole;
  return (
    <section className="companion">
      <div className="dial">
        <svg className="ring" viewBox="0 0 200 200" aria-hidden="true"><circle cx="100" cy="100" r="90" />{whole > 0 && <circle className="run" cx="100" cy="100" r="90" strokeDasharray={ROUND} strokeDashoffset={ROUND * (1 - Math.min(1, passed / whole))} />}</svg>
        <div><Axo mood={done ? "happy" : "reading"} size={150} /><p className="time" role="timer">{clock(passed)}</p></div>
      </div>
      <p role="status">{done ? "That's your time. Stop here, or finish the chapter." : "Put the phone down if you like. The time keeps running."}</p>
      <button type="button" className="primary big" onClick={onStop}>I've stopped reading</button>
    </section>
  );
}

function Pages({ book }: { book: Book }) {
  const [from, setFrom] = useState((book.last_page ?? 0) + 1);
  const [to, setTo] = useState(NaN);
  const key = useRef("");
  const { busy, error, run } = useAction();
  return (
    <form className="card stack wide" onSubmit={(e) => {
      e.preventDefault();
      key.current ||= crypto.randomUUID(); // the same tap, sent twice, logs once
      void run(async () => go(`/session/${(await api.logPages(book.id, from, to, key.current)).id}`, { replace: true }));
    }}>
      <div className="row" style={{ alignItems: "end" }}>
        <Field label="From page"><input className="pages" type="number" inputMode="numeric" required min={1} max={20000} value={from || ""} onChange={(e) => { key.current = ""; setFrom(e.target.valueAsNumber); }} /></Field>
        <Field label="To page"><input className="pages" type="number" inputMode="numeric" autoFocus required min={from || 1} max={(from || 1) + 999} value={to || ""} onChange={(e) => { key.current = ""; setTo(e.target.valueAsNumber); }} /></Field>
      </div>
      <p className="hint">Your pages count as soon as you tap. The rest is optional.</p>
      <Failure message={error} />
      <button className="primary big" style={{ justifySelf: "start" }} disabled={busy}>{busy ? "Saving…" : "Tell Axo what stayed"}</button>
    </form>
  );
}

import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { TIMER, stopTimer } from "../lib/drafts";
import { useLoad } from "../lib/hooks";
import { Link, go, smoothly } from "../lib/router";
import { Badge, Bones, Failure, Icon, Page } from "../ui";
import { clock } from "../session/Recorder";

const LENGTHS = [5, 10, 20];
const ROUND = 2 * Math.PI * 90;
interface Started { book: string; at: number; minutes: number }
const HOUR = 3_600_000, forgotten = (s: Started) => Date.now() - s.at > s.minutes * 60_000 + (s.minutes ? 2 : 5) * HOUR; // they fell asleep, or forgot to stop it

const saved = (book: string): Started | undefined => {
  try { const s = JSON.parse(localStorage.getItem(TIMER) ?? "null") as Started | null; return s?.book === book && !forgotten(s) ? s : undefined; } catch { return undefined; }
};

export const timing = (book: string) => saved(book) !== undefined;

/** A timer for reading a book of your own. When it stops, they say which pages, and choose what to do with them. */
export function Companion({ id }: { id: string }) {
  const { data: books, error, reload } = useLoad(api.books);
  const [started, setStarted] = useState(() => saved(id));
  const book = books?.find((b) => b.id === id);
  const begin = (minutes: number) => { const s = { book: id, at: Date.now(), minutes }; try { localStorage.setItem(TIMER, JSON.stringify(s)); } catch { /* private window: it lasts as long as the page */ } smoothly(() => setStarted(s)); };
  const stop = () => { stopTimer(); go(`/pages/${id}`, { replace: true }); };
  const back = <div><Link to="/" className="button quiet"><Icon name="back" />Home</Link></div>;
  if (!book) return <Page title="Your book" before={back}><Failure message={error ?? (books ? "That book isn't on your shelf." : undefined)} retry={error ? reload : undefined} />{!books && !error && <Bones label="Opening your book." heights={["20rem"]} />}</Page>;
  return (
    <Page title={started ? "Reading" : "How long have you got?"} before={back}>
      <p className="pencil"><cite>{book.title}</cite>{book.last_page && `, from page ${book.last_page + 1}`}</p>
      {started ? <Timer s={started} onStop={stop} /> : (
        <section className="field-card companion">
          <Badge icon="book" />
          <p>Pick up your book. This keeps the time, and nothing else.</p>
          <div className="row" style={{ justifyContent: "center" }}>{LENGTHS.map((m) => <button key={m} type="button" className={m === 5 ? "primary big" : "big"} onClick={() => begin(m)}>{m} min</button>)}<button type="button" className="big" onClick={() => begin(0)}>No limit</button></div>
          <Link to={`/pages/${id}`} className="button quiet">I already read</Link>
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
        <div><Icon name={done ? "check" : "book"} /><p className="time" role="timer">{clock(passed)}</p></div>
      </div>
      <p role="status">{done ? "That's your time. Stop here, or finish the chapter." : "Put the phone down if you like. The time keeps running."}</p>
      <div className="row" style={{ justifyContent: "center" }}><button type="button" className="primary big" onClick={onStop}>I've stopped reading</button><Link to={`/ask/${s.book}`} className="button">Ask Lumen</Link></div>
    </section>
  );
}

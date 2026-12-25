import { useCallback, useEffect, useRef, useState } from "react";
import { BASE, type Me, type Today as TodayData, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { Link, go } from "../lib/router";
import { Failure, Field, Listen, Page, Verdict, Working, day, plural } from "../ui";
import { AddBook } from "./Shelf";

export function Today({ me, onDue }: { me: Me; onDue: (n: number) => void }) {
  const { data: t, error, reload } = useLoad(api.today);
  const due = t?.due_ideas.length;
  useEffect(() => { if (due !== undefined) onDue(due); }, [due, onDue]);
  if (!t) return <Page title="Today"><Failure message={error} retry={reload} />{!error && <Working>Finding your place.</Working>}</Page>;
  const book = t.active_book;
  return (
    <Page title={`Today, ${day(t.local_day)}`} aside={<Margin t={t} />}>
      <Failure message={error} retry={reload} />
      {!book ? <>
        <p className="reading">What are you reading?</p>
        <AddBook me={me} onAdded={reload} />
      </> : (
        <section className="stack wide" aria-labelledby="book">
          <div><h2 id="book" style={{ fontSize: "1.75rem" }}>{book.title}</h2><p className="pencil">{[book.author, t.next_page && `next up, page ${t.next_page}`].filter(Boolean).join(", ")}</p>
            {book.lens === "hunt" && <p>Looking for: {book.hunt_question}</p>}</div>
          {t.open_session ? <OpenSession s={t.open_session} me={me} /> : <LogPages key={`${book.id} ${t.next_page}`} bookId={book.id} next={t.next_page ?? 1} />}
        </section>
      )}
      <Goal t={t} />
      {t.due_ideas.length > 0 && (
        <section className="section stack"><h2>{plural(t.due_ideas.length, "idea")} to meet again</h2><p>{t.due_ideas[0]!.cue}</p><Link to="/review" className="button">Answer from memory</Link></section>
      )}
      {t.due_actions.length > 0 && (
        <section className="section"><h2>You said you would</h2><ul className="lines">{t.due_actions.map((a) => <li key={a.session_id}><span>{a.action_line}</span><span className="pencil small">{day(a.local_day)}. Did you?</span></li>)}</ul></section>
      )}
      <Keeping />
    </Page>
  );
}

function OpenSession({ s, me }: { s: NonNullable<TodayData["open_session"]>; me: Me }) {
  const range = s.page_from === s.page_to ? `page ${s.page_from}` : `pages ${s.page_from} to ${s.page_to}`;
  const told = !["logged", "capturing", "retelling"].includes(s.state);
  return (
    <div className="stack">
      <p>{told ? `You're partway through ${range}.` : me.is_demo ? `Two pages are open for you: ${range}. Read them, close the book, and say what stayed.` : `You read ${range}. What stayed?`}</p>
      <Link to={`/session/${s.id}`} className="button primary big">{told ? "Carry on" : me.is_demo ? "Open the book" : "Say what stayed"}</Link>
    </div>
  );
}

function LogPages({ bookId, next }: { bookId: string; next: number }) {
  const [from, setFrom] = useState(next);
  const [to, setTo] = useState(NaN);
  const key = useRef("");
  const { busy, error, run } = useAction();
  return (
    <form className="stack wide" onSubmit={(e) => {
      e.preventDefault();
      key.current ||= crypto.randomUUID(); // the same tap, sent twice, logs once
      void run(async () => go(`/session/${(await api.logPages(bookId, from, to, key.current)).id}`));
    }}>
      <div className="row" style={{ alignItems: "end" }}>
        <Field label="I read from page"><input className="pages" type="number" inputMode="numeric" required min={1} max={20000} value={from || ""} onChange={(e) => { key.current = ""; setFrom(e.target.valueAsNumber); }} /></Field>
        <Field label="to page"><input className="pages" type="number" inputMode="numeric" required min={from || 1} max={(from || 1) + 999} value={to || ""} onChange={(e) => { key.current = ""; setTo(e.target.valueAsNumber); }} /></Field>
        <button className="primary big" disabled={busy}>{busy ? "Saving…" : "Say what stayed"}</button>
      </div>
      <p className="hint">Your pages count as soon as you tap. The rest is optional.</p>
      <Failure message={error} />
    </form>
  );
}

function Goal({ t }: { t: TodayData }) {
  const { pages_today: read, floor_met, goal_met } = t.streak;
  return (
    <section className="stack wide" aria-label="Pages today">
      <p className="num">{goal_met ? `${plural(read, "page")} today. That's your goal.` : floor_met ? `${plural(read, "page")} today. The day counts, and ${t.goal_pages - read} more makes your goal of ${t.goal_pages}.` : `${read ? `${plural(read, "page")} today.` : "Nothing logged today yet."} ${t.floor_pages - read} ${read ? "more " : ""}${t.floor_pages - read === 1 ? "page" : "pages"} keeps the day.`}</p>
      <div className="goal" aria-hidden="true"><i style={{ width: `${Math.min(100, (100 * read) / t.goal_pages)}%` }} />{t.floor_pages < t.goal_pages && <b style={{ left: `${(100 * t.floor_pages) / t.goal_pages}%` }} />}</div>
    </section>
  );
}

function Margin({ t }: { t: TodayData }) {
  const p = t.previously;
  const read = t.heat.filter((d) => d.pages > 0).length;
  return (
    <>
      {p && <section className="stack"><h2>Previously, in your words</h2><p className="reading">{p.text}</p><Listen src={`${BASE}/sessions/${p.session_id}/recap/audio`} label="Hear it" /></section>}
      {p?.open_question && <section><h2>Still wondering</h2><p>{p.open_question}</p></section>}
      <section>
        <h2>{t.streak.days ? `${plural(t.streak.days, "day")} in a row` : "A fresh start"}</h2>
        <p className="pencil small" style={{ marginBottom: "0.75rem" }}>{t.streak.rest_days ? `${plural(t.streak.rest_days, "rest day")} saved for when life happens.` : "Every five days you read earns a rest day."}</p>
        <Heat days={t.heat} goal={t.goal_pages} />
        <p className="pencil small" style={{ marginTop: "0.5rem" }}>Read on {plural(read, "day")} in the last 12 weeks.</p>
      </section>
    </>
  );
}

function Heat({ days, goal }: { days: TodayData["heat"]; goal: number }) {
  return <div className="heat" aria-hidden="true">{days.map((d) => <i key={d.day} title={`${day(d.day)}: ${plural(d.pages, "page")}`} style={{ "--level": `${d.pages ? 35 + Math.min(65, (65 * d.pages) / goal) : 0}%` } as React.CSSProperties} />)}</div>;
}

function Keeping() {
  const { data } = useLoad(useCallback(async () => (await api.vault()).filter((i) => i.in_queue && i.last_label).slice(0, 5), []));
  if (!data?.length) return null;
  return (
    <section className="section">
      <div className="head"><h2>Coming back to you</h2><Link to="/vault">All of it</Link></div>
      <ul className="lines">{data.map((i) => <li key={i.id}><span className="reading">{i.text_local ?? i.text}</span><span className="row small"><Verdict label={i.last_label!} /><span className="pencil">{i.book_title}{i.page_no !== null && `, p. ${i.page_no}`}</span></span></li>)}</ul>
    </section>
  );
}

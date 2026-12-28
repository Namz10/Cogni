import { type ReactNode, useEffect } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { Jugnu } from "../jugnu";
import { BASE, type LibraryBook, type Me, type Today, api } from "../lib/api";
import { useLoad } from "../lib/hooks";
import { placeName, plan, week } from "../lib/plan";
import { Link } from "../lib/router";
import { Bones, Failure, Icon, Listen, Meter, Page, day, minutes, plural } from "../ui";

export function Home({ me, onDue }: { me: Me; onDue: (n: number) => void }) {
  const { data: t, error, reload } = useLoad(api.today);
  const { data: library } = useLoad(api.library);
  const due = t?.due_ideas.length;
  useEffect(() => { if (due !== undefined) onDue(due); }, [due, onDue]);
  if (!t) return <Page title="Home"><Failure message={error} retry={reload} />{!error && <Bones label="Finding your place." heights={["12rem", "17rem", "15rem"]} />}</Page>;
  const books = library?.filter((b) => b.slug !== t.active_book?.library_slug && b.done.length < b.sittings);
  return (
    <Page title={greeting(me)} aside={<Margin t={t} />}>
      <Failure message={error} retry={reload} />
      {plan(t).action !== "choose" && <CarryOn t={t} me={me} library={library} />}
      <section className="section"><h2>What do you want to do?</h2><Three /></section>
      {books && books.length > 0 && (
        <section className="section"><div className="head"><h2>No book with you? Read one here.</h2><Link to="/shelf?add">Find any other book</Link></div><Rail books={books} /></section>
      )}
    </Page>
  );
}

/** The three things Cogni does. They share nothing, so no card mentions another. */
const Three = () => (
  <div className="three">
    <Feature to="/ask" name="Ask Jugnu" when="While you read" look={<><Jugnu glow="lit" size={92} /><p className="reading">What does <mark>melancholy</mark> mean here?</p></>}>
      Stuck on a word, a long sentence or a hidden meaning? Jugnu makes it simple, from the pages you've read. No spoilers.</Feature>
    <Feature to="/check" name="Check my memory" when="After you read" look={<div><p className="pencil small">You left out</p><p className="reading"><mark>we are made for co-operation, like feet, like hands</mark></p></div>}>
      Say what you read. Cogni compares it with your pages and shows what you missed.</Feature>
    <Feature to="/talk" name="Talk to Axo" when="Any time" look={<><Axo mood="curious" size={92} /><p className="axos">Wait, why did he do that?</p></>}>
      Axo is a curious friend who has never read your book. Explain it, get asked questions, see it from another side. Nothing is checked.</Feature>
  </div>
);

const Feature = ({ to, name, when, look, children }: { to: string; name: string; when: string; look: ReactNode; children: ReactNode }) => (
  <section className="card feature">
    <div className="look" aria-hidden="true">{look}</div>
    <div className="what"><p className="when">{when}</p><h3><Link to={to}>{name}</Link></h3><p>{children}</p></div>
    <span className="go" aria-hidden="true"><Icon name="next" /></span>
  </section>
);

function greeting(me: Me): string {
  const hour = new Date().getHours();
  const hello = hour < 4 ? "Still up" : hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  return me.is_demo ? hello : `${hello}, ${me.handle}`;
}

/** Back into the book: what they kept last time, the question they left open, and one button. */
function CarryOn({ t, me, library }: { t: Today; me: Me; library?: LibraryBook[] }) {
  const { action, to } = plan(t);
  const book = t.active_book, s = t.open_session, p = t.previously;
  const work = library?.find((b) => b.slug === book?.library_slug);
  const told = s && !["logged", "capturing", "retelling"].includes(s.state);
  const where = s ? (s.page_from === s.page_to ? `page ${s.page_from}` : `pages ${s.page_from} to ${s.page_to}`)
    : work && action === "library" ? lower(placeName(work.next_place, Number(to.split("/").pop()), work.sittings)) : action === "own" && book?.last_page ? `from page ${t.next_page}` : "";
  return (
    <section className="field-card carry-on" aria-labelledby="carry-on">
      {book && <Cover title={book.title} author={book.author} slug={book.library_slug} />}
      <div className="stack">
        <div><h2 id="carry-on">{s ? (told ? "Your results are ready" : me.is_demo ? "Two pages are open for you" : "You haven't said what you remember yet") : action === "finished" ? "You finished it!" : "Carry on"}</h2>
          <p><cite>{book?.title}</cite>{where && `, ${where}`}</p></div>
        {!s && p && <div><p className="small">Last time, in your words</p><p className="reading">{p.text}</p></div>}
        {!s && p?.open_question && <div><p className="small">You left this open</p><p className="open-question">{p.open_question}</p></div>}
        <div className="row">
          <Link to={to} className="button primary big">{s ? (told ? "See what stayed" : me.is_demo ? "Open the pages" : "Say it now") : action === "library" ? `Read for ${work ? minutes(work.words / work.sittings) : 2} minutes` : action === "finished" ? "Pick the next one" : "Read on"}</Link>
          {action === "own" && <Link to={`/check/${book!.id}`} className="button quiet">I already read</Link>}
          {!s && p && <Listen src={`${BASE}/sessions/${p.session_id}/recap/audio`} label="Hear last time" />}
        </div>
      </div>
    </section>
  );
}

const lower = (s: string) => s.replace(/^Part /, "part ");

export function Rail({ books }: { books: LibraryBook[] }) {
  return (
    <ul tabIndex={0} className="rail" aria-label="Books you can read here">{books.map((b) => {
      const next = Array.from({ length: b.sittings }, (_, i) => i + 1).find((n) => !b.done.includes(n)) ?? 1;
      return (
        <li key={b.slug}><Link to={`/read/${b.slug}/${next}`} className="book">
          <Cover title={b.title} author={b.author} slug={b.slug} />
          <strong lang={b.lang.slice(0, 2)}>{b.title}</strong>
          <span className="small pencil" lang={b.lang.slice(0, 2)}>{b.hook}</span>
          {b.done.length > 0 ? <Meter of={b.done.length / b.sittings} /> : null}
          <span className="small num">{b.done.length ? (b.next_place?.chapter ? `Next: ${placeName(b.next_place, next, b.sittings)}` : `${b.done.length} of ${b.sittings} parts read`) : `${plural(b.sittings, "part")}, ${minutes(b.words / b.sittings)} minutes each`}</span>
        </Link></li>
      );
    })}</ul>
  );
}

function Margin({ t }: { t: Today }) {
  const read = t.heat.filter((d) => d.pages > 0).length;
  const days = week(t.heat);
  const left = t.floor_pages - t.streak.pages_today;
  return (
    <>
      {t.due_ideas.length > 0 && (
        <section className="card section"><div><h2>{plural(t.due_ideas.length, "idea")} to review</h2><p>{t.due_ideas[0]!.cue}</p></div><div><Link to="/review" className="button">Answer from memory</Link></div></section>
      )}
      {t.due_actions.length > 0 && (
        <section className="card section"><h2>You said you would</h2><ul className="lines">{t.due_actions.map((a) => <li key={a.session_id}><span>{a.action_line}</span><span className="pencil small">{day(a.local_day)}. Did you?</span></li>)}</ul></section>
      )}
      <section className="card section">
        {t.streak.days ? <p className="streak"><b>{t.streak.days}</b> <span>{t.streak.days === 1 ? "day" : "days"} in a row</span></p> : <h2>{read ? "Pick it up again today" : "Your first week"}</h2>}
        <ol className="week">{days.map((d, i) => <li key={d.day} className={`${d.pages ? "read" : ""} ${i === 6 ? "today" : ""}`}><i>{d.pages > 0 && <Icon name="check" />}</i><span aria-hidden="true">{d.letter}</span><span className="sr">{day(d.day)}: {plural(d.pages, "page")}</span></li>)}</ol>
        <p className="pencil small num">{t.streak.goal_met ? `${plural(t.streak.pages_today, "page")} today. That's your goal.` : t.streak.floor_met ? `${plural(t.streak.pages_today, "page")} today, so the day counts.` : `${plural(left, t.streak.pages_today ? "more page" : "page")} ${left === 1 ? "keeps" : "keep"} the day.`} {t.streak.rest_days ? `${plural(t.streak.rest_days, "rest day")} saved.` : "Five days of reading earn one off."}</p>
      </section>
      {read > 1 && (
        <section className="card section"><h2>Twelve weeks</h2>
          <div className="heat" aria-hidden="true">{t.heat.map((d) => <i key={d.day} title={`${day(d.day)}: ${plural(d.pages, "page")}`} style={{ "--level": `${d.pages ? 35 + Math.min(65, (65 * d.pages) / t.goal_pages) : 0}%` } as React.CSSProperties} />)}</div>
          <p className="pencil small">You read on {plural(read, "day")}.</p></section>
      )}
    </>
  );
}

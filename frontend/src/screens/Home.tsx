import { type ReactNode, useEffect } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { Tembo } from "../tembo";
import { Lumen } from "../lumen";
import { type Hook, type LibraryBook, type Me, type OpenSession, type Today, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { placeName, plan, week } from "../lib/plan";
import { Link } from "../lib/router";
import { Bones, Failure, Icon, Meter, Page, day, minutes, plural } from "../ui";
import { Question, useHook, useReturn } from "./Hook";

export function Home({ me, onDue }: { me: Me; onDue: (n: number) => void }) {
  const { data: t, error, reload } = useLoad(api.today);
  const { data: library } = useLoad(api.library);
  const due = t?.due_ideas.length;
  useEffect(() => { if (due !== undefined) onDue(due); }, [due, onDue]);
  const next = t && plan(t);
  const { hook, asking, close } = useHook(t, next?.action === "library" || next?.action === "own");
  useReturn(reload);
  if (!t) return <Page title="Home"><Failure message={error} retry={reload} />{!error && <Bones label="Finding your place." heights={["12rem", "17rem", "15rem"]} />}</Page>;
  const books = library?.filter((b) => b.slug !== t.active_book?.library_slug && b.done.length < b.sittings);
  return (
    <Page title={greeting(me)} aside={<Margin t={t} onSkip={reload} />}>
      <Failure message={error} retry={reload} />
      {asking && hook && t.active_book && <Question hook={hook} book={t.active_book} to={plan(t).to} onClose={close} />}
      {plan(t).action !== "choose" && <CarryOn t={t} me={me} library={library} hook={hook} onSkip={reload} />}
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
    <Feature world="lumen" to="/ask" name="Ask Lumen" when="Clear a doubt" art={<Lumen glow="lit" size={124} />}>Stuck on a word or a hidden meaning? Lumen makes it simple, from the pages you've read. No spoilers.</Feature>
    <Feature world="tembo" to="/check" name="Tell Tembo" when="Check my memory" art={<Tembo mind="hello" size={124} />}>Say what you remember. Tembo shows what stuck, and what slipped away, in the book's own words.</Feature>
    <Feature world="axo" to="/talk" name="Talk to Axo" when="Just a chat" art={<Axo mood="curious" size={124} />}>A curious friend who has never read your book. Tell the story, get asked things. Nothing is checked.</Feature>
  </div>
);

const Feature = ({ world, to, name, when, art, children }: { world: string; to: string; name: string; when: string; art: ReactNode; children: ReactNode }) => (
  <section className={`solid of-${world} door`}>
    {art}
    <div className="what"><h3><Link to={to} className="whole">{name}</Link></h3><p className="when">{when}</p><p>{children}</p></div>
  </section>
);

function greeting(me: Me): string {
  const hour = new Date().getHours();
  const hello = hour < 4 ? "Still up" : hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  return me.is_demo ? hello : `${hello}, ${me.handle}`;
}

/** Back into the book: the question that waits where they stopped, and one button. */
function CarryOn({ t, me, library, hook, onSkip }: { t: Today; me: Me; library?: LibraryBook[]; hook: Hook | null; onSkip: () => void }) {
  const { action, to } = plan(t);
  const { busy, error, run } = useSkip(t.open_session?.id, onSkip);
  const book = t.active_book, s = action === "resume" ? t.open_session : null;
  const work = library?.find((b) => b.slug === book?.library_slug);
  const part = Number(to.split("/").pop());
  const told = s && TOLD(s.state);
  const where = s ? (s.page_from === s.page_to ? `page ${s.page_from}` : `pages ${s.page_from} to ${s.page_to}`)
    : work && action === "library" ? lower(placeName(placeOf(work, part), part, work.sittings)) : action === "own" && book?.last_page ? `from page ${t.next_page}` : "";
  return (
    <section className="solid sun carry-on" aria-labelledby="carry-on">
      {book && <Cover title={book.title} author={book.author} slug={book.library_slug} />}
      <div className="stack">
        <div><h2 id="carry-on" className={!s && hook && action !== "finished" ? "wonder" : undefined}>{s ? (told ? "Your results are ready" : me.is_demo ? "Two pages are open for you" : "Tembo is waiting to hear it") : action === "finished" ? "You finished it." : hook?.question ?? "Carry on"}</h2>
          <p><cite>{book?.title}</cite>{where && `, ${where}`}</p></div>
        <div className="row">
          <Link to={to} className="button primary big">{s ? (told ? "See what stuck" : me.is_demo ? "Open the pages" : "Say it now") : action === "library" ? `Read for ${work ? minutes(work.words / work.sittings) : 2} minutes` : action === "finished" ? "Pick the next one" : "Read on"}</Link>
          {action === "own" && <Link to={`/pages/${book!.id}`} className="button quiet">I already read</Link>}
          {s && !told && !me.is_demo && <button type="button" className="quiet" disabled={busy} onClick={run}>Skip this check</button>}
        </div>
        <Failure message={error} />
      </div>
    </section>
  );
}

const TOLD = (state: string) => !["logged", "capturing", "retelling"].includes(state);
const firstUnread = (b: LibraryBook) => Array.from({ length: b.sittings }, (_, i) => i + 1).find((n) => !b.done.includes(n)) ?? 1;
/** The chapter a part is in. The shelf only knows it for the first unread one. */
const placeOf = (b: LibraryBook, n: number) => (n === firstUnread(b) ? b.next_place : null);

function useSkip(id: string | undefined, onSkip: () => void) {
  const { busy, error, run } = useAction();
  return { busy, error, run: () => run(async () => { await api.check(id!, false); onSkip(); }) };
}

/** A check from another day, or one whose results were already on the screen. It waits here, so it never hides the book's question. */
function LeftOpen({ s, onSkip }: { s: OpenSession; onSkip: () => void }) {
  const { busy, error, run } = useSkip(s.id, onSkip);
  const told = TOLD(s.state);
  return (
    <section className="solid of-tembo section"><div><h2>{told ? "Your results are here" : "You left a check open"}</h2><p>{told ? "See what stuck, and finish when you like." : "Tembo would still like to hear what you remember."}</p></div>
      <div className="row"><Link to={`/session/${s.id}`} className="button">{told ? "See what stuck" : "Say it now"}</Link>{!told && <button type="button" className="quiet" style={{ margin: 0 }} disabled={busy} onClick={run}>Skip it</button>}</div>
      <Failure message={error} /></section>
  );
}

const lower = (s: string) => s.replace(/^Part /, "part ");

export function Rail({ books }: { books: LibraryBook[] }) {
  return (
    <ul tabIndex={0} className="rail" aria-label="Books you can read here">{books.map((b) => {
      const next = firstUnread(b);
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

function Margin({ t, onSkip }: { t: Today; onSkip: () => void }) {
  const read = t.heat.filter((d) => d.pages > 0).length;
  const days = week(t.heat);
  const left = t.floor_pages - t.streak.pages_today;
  return (
    <>
      {t.open_session && plan(t).action !== "resume" && <LeftOpen s={t.open_session} onSkip={onSkip} />}
      {!t.open_session && t.unchecked && t.unchecked.state === "logged" && <section className="card section"><div><h2>Still fresh?</h2><p>Tell Tembo or Axo about what you read last.</p></div><div><Link to={`/after/${t.unchecked.id}`} className="button">Choose one</Link></div></section>}
      {t.due_ideas.length > 0 && (
        <section className="solid of-tembo section"><div><h2>Tembo has {plural(t.due_ideas.length, "question")}</h2><p>{t.due_ideas[0]!.cue}</p></div><div><Link to="/memory" className="button">Answer from memory</Link></div></section>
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

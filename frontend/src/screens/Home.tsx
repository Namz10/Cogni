import { type ReactNode, useEffect, useState } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { Tembo } from "../tembo";
import { Lumen } from "../lumen";
import { type Hook, type LibraryBook, type Me, type OpenSession, type Today, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { placeName, plan, week } from "../lib/plan";
import { Link } from "../lib/router";
import { Bones, Failure, Icon, Meter, Page, day, minutes, plural } from "../ui";
import { timing } from "./Companion";
import { Question, useHook, useReturn } from "./Hook";

export function Home({ me, onDue }: { me: Me; onDue: (n: number) => void }) {
  const { data: t, error, reload } = useLoad(api.today);
  const { data: library } = useLoad(api.library);
  const due = t?.due_ideas.length;
  useEffect(() => { if (due !== undefined) onDue(due); }, [due, onDue]);
  const [asked] = useState(() => new URLSearchParams(location.search).has("asked")); // they tapped the question on their phone
  const next = t && plan(t, asked);
  const { hook, asking, close } = useHook(t, next?.action === "library" || next?.action === "own");
  useReturn(reload);
  if (!t || !next) return <Page title="Home"><Failure message={error} retry={reload} />{!error && <Bones label="Finding your place." heights={["12rem", "17rem", "15rem"]} />}</Page>;
  const books = library?.filter((b) => b.slug !== t.active_book?.library_slug && b.done.length < b.sittings);
  const here = books && books.length > 0 && (
    <section className="section"><div className="head"><h2>{next.action === "choose" ? "Start with a story" : "No book with you? Read one here."}</h2><Link to="/shelf?add">Find any other book</Link></div><Rail books={books} /></section>
  );
  const fresh = next.action === "choose";
  return (
    <Page title={greeting(me)} aside={<Margin t={t} resuming={next.action === "resume"} onSkip={reload} />}>
      <Failure message={error} retry={reload} />
      {asking && hook && t.active_book && <Question hook={hook} book={t.active_book} to={next.to} onClose={close} />}
      {me.is_demo && t.heat.some((d) => d.pages > 0) && <Keep />}
      {!fresh && <CarryOn t={t} next={next} library={library} hook={hook} onSkip={reload} />}
      {fresh && here}
      <section className="section"><h2>What do you want to do?</h2><Three /></section>
      {!fresh && here}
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

/** Names are kept in small letters, so that nobody can take "Meera" when there is a "meera". They are still names. */
export const asName = (handle: string) => handle.replace(/(^|[\s-])\p{Ll}/gu, (c) => c.toUpperCase());

function greeting(me: Me): string {
  const hour = new Date().getHours();
  const hello = hour < 4 ? "Still up" : hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  return me.is_demo ? hello : `${hello}, ${asName(me.handle)}`;
}

/** For someone trying the sample, once there is something to lose. */
const Keep = () => (
  <section className="card keep"><p>You're in the sample. It's deleted a day after you started.</p><Link to="/settings#keep" className="button">Keep it, free</Link></section>
);

/** Back into the book: the question that waits where they stopped, and one button. */
function CarryOn({ t, next: { action, to }, library, hook, onSkip }: { t: Today; next: ReturnType<typeof plan>; library?: LibraryBook[]; hook: Hook | null; onSkip: () => void }) {
  const { busy, error, run } = useSkip(t.open_session?.id, onSkip);
  const book = t.active_book, s = action === "resume" ? t.open_session : null;
  const work = library?.find((b) => b.slug === book?.library_slug);
  const part = Number(to.split("/").pop());
  const where = s ? (s.page_from === s.page_to ? `page ${s.page_from}` : `pages ${s.page_from} to ${s.page_to}`)
    : work && action === "library" ? lower(placeName(placeOf(work, part), part, work.sittings)) : action === "own" && book?.last_page ? `from page ${t.next_page}` : "";
  return (
    <section className="solid sun carry-on" aria-labelledby="carry-on">
      {book && <Cover title={book.title} author={book.author} slug={book.library_slug} />}
      <div className="stack">
        <div><h2 id="carry-on" className={!s && hook && action !== "finished" ? "wonder" : undefined}>{s ? "Tembo is waiting to hear it" : action === "finished" ? "You finished it." : hook?.question ?? "Carry on"}</h2>
          <p><cite>{book?.title}</cite>{where && `, ${where}`}</p></div>
        <div className="row">
          <Link to={to} className="button primary big">{s ? "Say it now" : action === "library" ? `Read for ${work ? minutes(work.words / work.sittings) : 2} minutes` : action === "finished" ? "Pick the next one" : book && timing(book.id) ? "Back to your timer" : "Read on"}</Link>
          {action === "own" && <Link to={`/pages/${book!.id}`} className="button quiet">I already read</Link>}
          {s && <button type="button" className="quiet" disabled={busy} onClick={run}>Skip this check</button>}
        </div>
        <Failure message={error} />
      </div>
    </section>
  );
}

/** The chapter a part is in. The shelf only knows it for the next one. */
const placeOf = (b: LibraryBook, n: number) => (n === b.next_sitting ? b.next_place : null);

function useSkip(id: string | undefined, onSkip: () => void) {
  const { busy, error, run } = useAction();
  return { busy, error, run: () => run(async () => { await api.check(id!, false); onSkip(); }) };
}

const LEFT: Record<OpenSession["step"], [string, string, string]> = {
  tell: ["You left a check open", "Tembo would still like to hear what you remember of", "Say it now"],
  told: ["Tembo has your words", "Open it, and they are compared with", "See how it went"],
  results: ["Your results are here", "See what stuck from", "See what stuck"],
  kept: ["Your words are saved", "Look at them again, and finish when you like:", "Open it"],
};

/** A check of another book or another day, or one that was told already. It waits here with its book's name, so it never hides the question. */
function LeftOpen({ s, onSkip }: { s: OpenSession; onSkip: () => void }) {
  const { busy, error, run } = useSkip(s.id, onSkip);
  const [title, about, button] = LEFT[s.step];
  return (
    <section className="solid of-tembo section"><div><h2>{title}</h2><p>{about} <cite>{s.book_title}</cite>.</p></div>
      <div className="row"><Link to={`/session/${s.id}`} className="button">{button}</Link>{s.step === "tell" && <button type="button" className="quiet" style={{ margin: 0 }} disabled={busy} onClick={run}>Skip it</button>}</div>
      <Failure message={error} /></section>
  );
}

/** What they said they would do, asked once. */
function Did({ a, onDone }: { a: Today["due_actions"][number]; onDone: () => void }) {
  const { busy, error, run } = useAction();
  const [kept, setKept] = useState(false);
  const say = (done: boolean) => run(async () => { await api.answerAction(a.session_id, done); if (done) setKept(true); else onDone(); });
  if (kept) return <li role="status"><strong>You did it.</strong><span className="pencil">{a.action_line}</span></li>;
  return (
    <li><span>{a.action_line}</span><span className="pencil small">{day(a.local_day)}. Did you?</span>
      <span className="row small"><button type="button" disabled={busy} onClick={() => say(true)}><Icon name="check" />I did</button><button type="button" className="quiet" disabled={busy} onClick={() => say(false)}>Let it go</button></span>
      <Failure message={error} /></li>
  );
}

const lower = (s: string) => s.replace(/^Part /, "part ");

export function Rail({ books }: { books: LibraryBook[] }) {
  return (
    <ul tabIndex={0} className="rail" aria-label="Books you can read here">{books.map((b) => {
      const next = b.next_sitting;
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

function Margin({ t, resuming, onSkip }: { t: Today; resuming: boolean; onSkip: () => void }) {
  const read = t.heat.filter((d) => d.pages > 0).length;
  const days = week(t.heat), off = (day: string) => t.streak.rested.includes(day);
  const left = t.floor_pages - t.streak.pages_today;
  return (
    <>
      {t.open_session && !resuming && <LeftOpen s={t.open_session} onSkip={onSkip} />}
      {!t.open_session && t.unchecked && t.unchecked.state === "logged" && !t.unchecked.declined && Date.parse(t.local_day) - Date.parse(t.unchecked.local_day) <= 2 * 864e5 && <section className="card section"><div><h2>Still fresh?</h2><p>Tell Tembo or Axo about what you read last.</p></div><div><Link to={`/after/${t.unchecked.id}`} className="button">Choose one</Link></div></section>}
      {t.due_ideas.length > 0 && (
        <section className="solid of-tembo section"><div><h2>Tembo has {plural(t.due_ideas.length, "question")}</h2><p><cite>{t.due_ideas[0]!.book_title}</cite>: {t.due_ideas[0]!.cue}</p></div><div><Link to="/memory" className="button">Answer from memory</Link></div></section>
      )}
      {t.due_actions.length > 0 && (
        <section className="card section"><h2>What you planned</h2><ul className="lines">{t.due_actions.map((a) => <Did key={a.session_id} a={a} onDone={onSkip} />)}</ul></section>
      )}
      <section className="card section">
        {t.streak.days ? <p className="streak"><b>{t.streak.days}</b> <span>{t.streak.days === 1 ? "day" : "days"} in a row</span></p> : <h2>{read ? "Pick it up again today" : "Your first week"}</h2>}
        <ol className="week">{days.map((d) => <li key={d.day} className={`${d.pages ? "read" : ""} ${d.today ? "today" : ""} ${d.ahead ? "ahead" : ""} ${off(d.day) ? "off" : ""}`} title={off(d.day) ? "A day off" : undefined}><i>{d.pages > 0 ? <Icon name="check" /> : off(d.day) && <Icon name="moon" />}</i><span aria-hidden="true">{d.letter}</span><span className="sr">{day(d.day)}: {d.ahead ? "still to come" : off(d.day) ? "a day off" : plural(d.pages, "page")}</span></li>)}</ol>
        <p className="pencil small num">{t.streak.goal_met ? `${plural(t.streak.pages_today, "page")} today. That's your goal.` : t.streak.floor_met ? `${plural(t.streak.pages_today, "page")} today, so the day counts.` : `${plural(left, t.streak.pages_today ? "more page" : "page")} ${left === 1 ? "keeps" : "keep"} the day.`} {t.streak.rest_days ? `${plural(t.streak.rest_days, "rest day")} saved.` : days.some((d) => off(d.day)) ? "Your day off kept the count." : "Five days of reading earn one off."}</p>
      </section>
      {read > 1 && (
        <section className="card section"><h2>Twelve weeks</h2>
          <div className="heat" aria-hidden="true">{t.heat.map((d) => <i key={d.day} title={`${day(d.day)}: ${plural(d.pages, "page")}`} style={{ "--level": `${d.pages ? 35 + Math.min(65, (65 * d.pages) / t.goal_pages) : 0}%` } as React.CSSProperties} />)}</div>
          <p className="pencil small">You read on {plural(read, "day")}.</p></section>
      )}
    </>
  );
}

import { useEffect } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { BASE, type LibraryBook, type Me, type Today as TodayData, api } from "../lib/api";
import { useLoad } from "../lib/hooks";
import { plan, week } from "../lib/plan";
import { Link } from "../lib/router";
import { Bones, Failure, Icon, Listen, Meter, Page, day, minutes, plural } from "../ui";

export function Today({ me, onDue }: { me: Me; onDue: (n: number) => void }) {
  const { data: t, error, reload } = useLoad(api.today);
  const { data: library } = useLoad(api.library);
  const due = t?.due_ideas.length;
  useEffect(() => { if (due !== undefined) onDue(due); }, [due, onDue]);
  if (!t) return <Page title="Today"><Failure message={error} retry={reload} />{!error && <Bones label="Finding your place." heights={["17rem", "7rem", "15rem"]} />}</Page>;
  const now = plan(t);
  const others = library?.filter((b) => b.slug !== t.active_book?.library_slug && b.done.length < b.sittings);
  return (
    <Page title={greeting(me)} aside={<Margin t={t} />}>
      <Failure message={error} retry={reload} />
      {now.action === "choose" ? <Choose library={library} /> : <Next t={t} me={me} library={library} />}
      {t.due_ideas.length > 0 && (
        <section className="card nudge"><Axo mood="asleep" size={96} />
          <div><h2>{plural(t.due_ideas.length, "idea")} to wake up</h2><p>{t.due_ideas[0]!.cue}</p><Link to="/review" className="button">Answer from memory</Link></div></section>
      )}
      {t.due_actions.length > 0 && (
        <section className="card section"><h2>You said you would</h2><ul className="lines">{t.due_actions.map((a) => <li key={a.session_id}><span>{a.action_line}</span><span className="pencil small">{day(a.local_day)}. Did you?</span></li>)}</ul></section>
      )}
      {now.action !== "choose" && others && others.length > 0 && (
        <section className="section"><div className="head"><h2>In the mood for something else?</h2><Link to="/shelf">All books</Link></div><Rail books={others} /></section>
      )}
    </Page>
  );
}

function greeting(me: Me): string {
  const hour = new Date().getHours();
  const hello = hour < 4 ? "Still up" : hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  return me.is_demo ? hello : `${hello}, ${me.handle}`;
}

/** The one thing to do now. Everything else on this screen is quieter. */
function Next({ t, me, library }: { t: TodayData; me: Me; library?: LibraryBook[] }) {
  const { action, to, steps } = plan(t);
  const book = t.active_book, s = t.open_session;
  const work = library?.find((b) => b.slug === book?.library_slug);
  const told = s && !["logged", "capturing", "retelling"].includes(s.state);
  const question = !s && t.previously?.open_question;
  const read = t.streak.pages_today;
  return (
    <section className="field-card today-hero" aria-label="Next">
      <ol className="path">{["Read", "Say", "Keep"].map((name, i) => <li key={name} className={steps[i]}>{name}{steps[i] === "done" && <span className="sr"> (done)</span>}</li>)}</ol>
      <div className="who">
        {book && <Cover title={book.title} author={book.author} slug={book.library_slug} />}
        <div className="stack" style={{ gap: "0.5rem" }}>
          {s ? <h2>{told ? "You're nearly there" : me.is_demo ? "Two pages are open for you" : "What stayed with you?"}</h2>
            : action === "finished" ? <h2>You finished it!</h2>
            : question ? <><p>You left this open last time:</p><h2 className="open-question">{question}</h2></>
            : <h2>{book?.last_page ? "Ready for the next part?" : "Let's begin"}</h2>}
          <p>{book?.title}{work && action === "library" && `, part ${to.split("/").pop()} of ${work.sittings}`}{!work && book?.last_page && !s ? `, from page ${t.next_page}` : ""}{s && `, ${s.page_from === s.page_to ? `page ${s.page_from}` : `pages ${s.page_from} to ${s.page_to}`}`}</p>
        </div>
      </div>
      <div className="row">
        <Link to={to} className="button primary big">{s ? (told ? "Finish up" : me.is_demo ? "Open the book" : "Tell Axo") : action === "library" ? `Read for ${work ? minutes(work.words / work.sittings) : 2} minutes` : action === "finished" ? "Pick the next one" : "Read with Axo"}</Link>
        {action === "own" && <Link to={`${to}?log`} className="button quiet">I already read</Link>}
      </div>
      <p className="small num">{t.streak.goal_met ? `${plural(read, "page")} today. That's your goal.` : t.streak.floor_met ? `${plural(read, "page")} today, so the day counts. Your goal is ${t.goal_pages}.` : `${t.floor_pages - read} ${read ? "more " : ""}${t.floor_pages - read === 1 ? "page keeps" : "pages keep"} the day.`}</p>
    </section>
  );
}

function Choose({ library }: { library?: LibraryBook[] }) {
  return (
    <>
      <section className="field-card nudge"><Axo mood="hello" size={132} />
        <div><h2>Hi, I'm Axo.</h2><p>I've never read any of these. Pick one, read for a couple of minutes, and tell me what happens?</p></div></section>
      {library ? <Rail books={library} /> : <Bones label="Fetching the books." heights={["16rem"]} />}
      <section className="card nudge"><Cover title="Your book" small /><div><h2>Reading something already?</h2><p>Paper or screen, any language on the list.</p><Link to="/shelf?add" className="button"><Icon name="plus" />Add my own book</Link></div></section>
    </>
  );
}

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
          <span className="small num">{b.done.length ? `${b.done.length} of ${b.sittings} parts read` : `${plural(b.sittings, "part")}, ${minutes(b.words / b.sittings)} minutes each`}</span>
        </Link></li>
      );
    })}</ul>
  );
}

function Margin({ t }: { t: TodayData }) {
  const p = t.previously;
  const read = t.heat.filter((d) => d.pages > 0).length;
  const days = week(t.heat);
  return (
    <>
      <section className="card section">
        {t.streak.days ? <p className="streak"><b>{t.streak.days}</b> <span>{t.streak.days === 1 ? "day" : "days"} in a row</span></p> : <h2>{read ? "Pick it up again today" : "Your first week"}</h2>}
        <ol className="week">{days.map((d, i) => <li key={d.day} className={`${d.pages ? "read" : ""} ${i === 6 ? "today" : ""}`}><i>{d.pages > 0 && <Icon name="check" />}</i><span aria-hidden="true">{d.letter}</span><span className="sr">{day(d.day)}: {plural(d.pages, "page")}</span></li>)}</ol>
        <p className="pencil small">{t.streak.rest_days ? `${plural(t.streak.rest_days, "rest day")} saved for when life happens.` : "Two pages fill a day. Five days of reading earn one off."}</p>
      </section>
      {p && <section className="card section"><h2>Previously, in your words</h2><p className="reading">{p.text}</p><Listen src={`${BASE}/sessions/${p.session_id}/recap/audio`} label="Hear it" /></section>}
      {read > 1 && (
        <section className="card section"><h2>Twelve weeks</h2>
          <div className="heat" aria-hidden="true">{t.heat.map((d) => <i key={d.day} title={`${day(d.day)}: ${plural(d.pages, "page")}`} style={{ "--level": `${d.pages ? 35 + Math.min(65, (65 * d.pages) / t.goal_pages) : 0}%` } as React.CSSProperties} />)}</div>
          <p className="pencil small">You read on {plural(read, "day")}.</p></section>
      )}
    </>
  );
}

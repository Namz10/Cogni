import { type ReactNode, useCallback } from "react";
import { Axo } from "../axo";
import { Lumen } from "../lumen";
import { Tembo } from "../tembo";
import { type AfterReading, ApiError, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { placeName } from "../lib/plan";
import { Link, go } from "../lib/router";
import { Bones, Confirm, Failure, Icon, Page, Quote, day, plural } from "../ui";

/** The end of a reading, and two things to do with it. They stay apart: Tembo checks, Axo only talks. */
export function After({ id }: { id: string }) {
  const { data: a, error, reload } = useLoad(useCallback(() => api.after(id), [id]));
  if (!a) return <Page title="Done reading"><Failure message={error} retry={reload} />{!error && <Bones label="Counting your pages." heights={["3rem", "20rem"]} />}</Page>;
  const l = a.library, over = !!l && l.sitting >= l.sittings;
  return (
    <Page title={over ? (a.finished ? "You finished the book" : "That was the last part") : l ? `${placeName(l.place, l.sitting, l.sittings).replace(/ of \d+$/, "")}, done` : "Pages done"}>
      <p className="pencil"><cite>{a.book_title}</cite>{!l && `, ${a.page_from === a.page_to ? `page ${a.page_from}` : `pages ${a.page_from} to ${a.page_to}`}`}</p>
      {a.finished && <Finished f={a.finished} />}
      {a.answered && <Answered a={a.answered} />}
      {l && !over && <div><Link to={`/read/${l.slug}/${l.sitting + 1}`} className="button primary big">Read part {l.sitting + 1}<Icon name="next" /></Link></div>}
      {a.skipped && <section className="card stack"><p>You skipped ahead to this part{over ? ". The ones you passed over are still there, in Books." : ", so next time Cogni goes on from here."}</p><div><TakeBack id={a.id} label="Only looking? Take it back" sure="Don't count this part" /></div></section>}
      <Doors a={a} heading="What would you like to do with it?" />
      <div className="row">
        {over && <Link to="/shelf" className="button big">Pick the next book</Link>}
        <Link to="/" className="button big">That's enough for today</Link>
        {!l && a.state === "logged" && <WrongPages id={a.id} />}
      </div>
    </Page>
  );
}

/** The last page of the last part. What they did, in numbers that are theirs. */
export const Finished = ({ f, own = false }: { f: NonNullable<AfterReading["finished"]>; own?: boolean }) => (
  <section className="solid sun finale">
    <div className="cheer" aria-hidden="true"><Lumen glow="lit" size={110} /><Tembo mind="proud" size={150} /><Axo mood="hello" size={118} /></div>
    <h2 className="wonder">{own ? "Another book you can call read." : "From the first page to the last."}</h2>
    <p hidden={own && f.days === 1 && !f.ideas}>{f.days === 1 ? (own ? "" : "Start to end in one day.") : `You began on ${day(f.since)}. It took ${f.days} days of reading.`}{f.ideas > 0 && ` ${plural(f.ideas, "idea")} from it ${f.ideas === 1 ? "is" : "are"} yours now.`}</p>
  </section>
);

const Answered = ({ a }: { a: NonNullable<AfterReading["answered"]> }) => (
  <section className="field-card section">
    <div><p className="small">You wanted to know</p><h2 className="wonder">{a.question}</h2></div>
    {a.guess && <p><span className="small">Your guess: </span>{a.guess}</p>}
    {a.quote ? <Quote text={a.quote} page={a.page_no} /> : <p>{a.still_open ? "Not answered yet. Keep it in mind as you read on." : "What do you think, now that you've read on?"}</p>}
  </section>
);

/** A slip of the finger shouldn't stay in someone's record for good. */
export const WrongPages = ({ id }: { id: string }) => <TakeBack id={id} label="Wrong pages?" sure="Take these pages back" />;

function TakeBack({ id, label, sure }: { id: string; label: string; sure: string }) {
  const { busy, error, run } = useAction();
  return <><Confirm label={label} sure={sure} busy={busy} onConfirm={() => run(async () => { await api.undoPages(id); go("/", { replace: true }); })} /><Failure message={error} /></>;
}

/** The questions for this part are usually ready. If they are still being made, wait for them a little longer. */
export async function check(id: string, tries = 4): Promise<Awaited<ReturnType<typeof api.check>>> {
  try {
    return await api.check(id);
  } catch (e) {
    if (tries > 1 && e instanceof ApiError && e.code === "part_not_ready") return check(id, tries - 1);
    throw e;
  }
}

/** The two doors. `checked` once Tembo has already had their turn. */
export function Doors({ a, heading, checked = false }: { a: Pick<AfterReading, "id" | "book_id" | "state">; heading: string; checked?: boolean }) {
  const { busy, error, run } = useAction();
  const done = checked || a.state === "sealed";
  return (
    <section className="section" aria-labelledby="doors"><h2 id="doors">{heading}</h2>
      <div className={done ? "doors one" : "doors"}>
        {!done && <Door world="tembo" name="Tell Tembo" kind="Check my memory" art={<Tembo mind="hello" size={150} />} busy={busy}
          onOpen={() => run(async () => { await check(a.id); go(`/session/${a.id}`); })}>Say what you remember. Tembo shows you what stuck and what slipped away, in the book's own words.</Door>}
        <Door world="axo" name="Talk to Axo" kind="Just a chat" art={<Axo mood="curious" size={150} />} busy={busy}
          onOpen={() => run(async () => go(`/talk/${(await api.startTalk({ book_id: a.book_id })).id}`))}>Tell a friend who has never read it. Axo gets curious and asks things. Nothing is checked.</Door>
      </div>
      <div role="status">{busy && <p className="pencil">One moment…</p>}</div>
      <Failure message={error} />
    </section>
  );
}

const Door = ({ world, name, kind, art, busy, onOpen, children }: { world: "tembo" | "axo"; name: string; kind: string; art: ReactNode; busy: boolean; onOpen: () => void; children: ReactNode }) => (
  <div className={`solid of-${world} door`}>
    {art}
    <div className="what"><h3><button type="button" className="whole" disabled={busy} onClick={onOpen}>{name}</button></h3><p className="when">{kind}</p><p>{children}</p></div>
    <span className="go" aria-hidden="true"><Icon name="next" /></span>
  </div>
);

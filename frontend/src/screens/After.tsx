import { type ReactNode, useCallback } from "react";
import { Axo } from "../axo";
import { Tembo } from "../tembo";
import { type AfterReading, ApiError, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { placeName } from "../lib/plan";
import { Link, go } from "../lib/router";
import { Bones, Failure, Icon, Page, Quote } from "../ui";

/** The end of a reading, and two things to do with it. They stay apart: Tembo checks, Axo only talks. */
export function After({ id }: { id: string }) {
  const { data: a, error, reload } = useLoad(useCallback(() => api.after(id), [id]));
  if (!a) return <Page title="Done reading"><Failure message={error} retry={reload} />{!error && <Bones label="Counting your pages." heights={["3rem", "20rem"]} />}</Page>;
  const l = a.library, over = !!l && l.sitting >= l.sittings;
  return (
    <Page title={over ? "You finished the book" : l ? `${placeName(l.place, l.sitting, l.sittings).replace(/ of \d+$/, "")}, done` : "Pages done"}>
      <p className="pencil"><cite>{a.book_title}</cite>{!l && `, ${a.page_from === a.page_to ? `page ${a.page_from}` : `pages ${a.page_from} to ${a.page_to}`}`}</p>
      {a.answered && <Answered a={a.answered} />}
      <Doors a={a} heading="What would you like to do with it?" />
      <div className="row">
        {l && !over && <Link to={`/read/${l.slug}/${l.sitting + 1}`} className="button big">Read part {l.sitting + 1}</Link>}
        {over && <Link to="/shelf" className="button big">Pick the next book</Link>}
        <Link to="/" className="button big quiet" style={{ margin: 0 }}>That's enough for today</Link>
      </div>
    </Page>
  );
}

const Answered = ({ a }: { a: NonNullable<AfterReading["answered"]> }) => (
  <section className="field-card section">
    <div><p className="small">You wanted to know</p><h2 className="wonder">{a.question}</h2></div>
    {a.guess && <p><span className="small">Your guess: </span>{a.guess}</p>}
    <Quote text={a.quote} page={a.page_no} />
  </section>
);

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

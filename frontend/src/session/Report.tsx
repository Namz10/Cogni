import { Suspense, lazy, useState } from "react";
import { Tembo } from "../tembo";
import { type Label, type Me, type Report as ReportData, type ReportItem, type Status, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { sums } from "../lib/results";
import { Link } from "../lib/router";
import { Doors } from "../screens/After";
import { Failure, Quote, Room, Verdict, VERDICTS } from "../ui";
import { Pages } from "./Pages";
import { Seal } from "./Seal";

const Trace = lazy(() => import("./Trace"));
const CHOICES: Label[] = ["recalled", "partial", "contradicted", "absent"];
const TELLING = new Set<Label>(["recalled_after_cue", "partial", "still_contradicted", "could_not_answer"]); // where the heading above doesn't already say it

interface Props { me: Me; report: ReportData; status: Status; onReport: (r: ReportData) => void; onStatus: (s: Status) => void }

const GROUPS: { name: string; labels: Label[]; about?: string }[] = [
  { name: "You remembered", labels: ["recalled", "recalled_after_cue", "partial"] },
  { name: "The book says it differently", labels: ["contradicted", "still_contradicted"] },
  { name: "You left out", labels: ["absent", "could_not_answer"], about: "Tembo didn't find these in what you said. They come back as questions in Memory." },
  { name: "Couldn't tell", labels: ["unsure"], about: "You came near these, but not clearly enough for Cogni to judge." },
];

export function Report({ me, report, status, onReport, onStatus }: Props) {
  const [showing, setShowing] = useState(false);
  const { state, items, verified_pages: verified, logged_pages: logged } = report;
  const results = GROUPS.map((g) => ({ ...g, items: items.filter((i) => g.labels.includes(i.label)) })).filter((g) => g.items.length).map((g) => (
    <section key={g.name} className="section results">
      <div><h2>{g.name} <span className="pencil num">{g.items.length}</span></h2>{g.about && <p className="pencil small">{g.about}</p>}</div>
      <ol className="pairs">{g.items.map((i) => <Pair key={i.idea_id} item={i} session={report.id} lang={me.speak_lang} open={state !== "sealed"} onReport={onReport} />)}</ol>
    </section>
  ));
  const { came, cheer, detail } = sums(items.map((i) => i.label));
  const checked = items.length > 0 && <div className="solid of-tembo meet"><Tembo mind={came * 2 >= items.length ? "proud" : "hello"} size={110} />
    <div className="stack"><h2>{cheer}</h2><p>{detail}Tembo compares your words with the main {items.length === 1 ? "idea" : "ideas"} of {verified === logged ? (logged === 1 ? "your page" : "these pages") : `${verified} of the ${logged} pages you read`}, and nothing else. Anything else you said isn't marked, and Tembo can miss a mistake.</p></div></div>;
  const heard = report.transcript && <Transcript report={report} onStatus={onStatus} />;
  return (
    <>
      {state === "sealed" ? <>
        <Finished report={report} />
        {(items.length > 0 || heard) && <details><summary>See this check again</summary><div className="section" style={{ paddingTop: "1.25rem", gap: "1.75rem" }}>{checked}{results}<Asked report={report} />{heard}</div></details>}
      </> : <>
        {checked}
        {status.step === "no_verdicts" && <p>{status.progress_msg}</p>}
        {!verified && report.library && <p>The check for this part couldn't be made, so there is nothing to compare your words with. They are kept.</p>}
        {!verified && !report.library && (
          <section className="card section"><h2>Nothing to check this against yet</h2>
            <p>Cogni has your words, but not the pages, so it can't say what you remembered or left out.{!me.is_demo && " Add them and it will."}</p>
            {!me.is_demo && <Pages from={report.page_from} to={report.page_to} retake={status.retake_request} send={async (...sent) => onStatus(await api.sendPages(report.id, ...sent))} />}</section>
        )}
        {results}
        <Seal report={report} onSealed={onReport} />
        <Asked report={report} />
        {verified > 0 && !report.library && <p>A line you still can't follow? <Link to={`/ask/${report.book_id}`}>Ask Lumen now</Link>, while your pages are here. Cogni deletes them when you're done.</p>}
        {heard}
      </>}
      <div><button type="button" onClick={() => setShowing(true)}>Show the working</button></div>
      {showing && <Suspense><Trace id={report.id} onClose={() => setShowing(false)} /></Suspense>}
    </>
  );
}

/** Checks made before 28 December 2026 also asked questions. */
const Asked = ({ report }: { report: ReportData }) => report.questions.length > 0 && (
  <section className="card section"><h2>Questions you were asked</h2>
    <ul className="lines">{report.questions.map((q, n) => <li key={n}><strong>{q.question}</strong><span>{q.answer ?? "(left open)"}</span></li>)}</ul></section>
);

function Finished({ report }: { report: ReportData }) {
  const { library, spark } = report;
  const next = library && library.sitting < library.sittings ? library.sitting + 1 : undefined;
  return (
    <>
      <section className="solid of-tembo finished">
        <Tembo mind="proud" size={150} />
        {report.takeaway ? <p className="keepsake">{report.takeaway}</p>
          : <p className="keepsake">{sums(report.items.map((i) => i.label)).keep}</p>}
        <Link to="/memory" className="button">See it in Memory</Link>
      </section>
      {spark && (
        <section className="card section"><h2>{spark.relation === "agrees" ? "You've met this idea before" : "Two of your books disagree"}</h2>
          <p>{spark.line}</p><blockquote>{spark.text} <cite>{spark.book_title}</cite></blockquote></section>
      )}
      <section className="card next-up">
        {report.open_question && <div><p className="pencil small">Still open</p><h2 className="wonder">{report.open_question}</h2><Link to={`/ask/${report.book_id}?q=${encodeURIComponent(report.open_question)}`}>Ask Lumen about it</Link></div>}
        {report.action_line && <p><span className="pencil">Your plan:</span> {report.action_line}</p>}
        <div className="row" style={{ flexWrap: "wrap" }}>
          {next && <Link to={`/read/${library!.slug}/${next}`} className="button primary big">Read part {next}</Link>}
          {library && !next && <Link to="/shelf" className="button primary big">You finished it. Pick the next one</Link>}
          <Link to="/" className={library ? "button quiet" : "button primary big"}>{next ? "That's enough for today" : "Back to Home"}</Link>
        </div>
      </section>
      <Doors a={report} heading="Or tell a friend about it" checked />
    </>
  );
}

const SAY: Partial<Record<Label, string>> = { recalled: "I remembered it", partial: "I had half of it", contradicted: "The book says otherwise", absent: "I left it out" };

function Pair({ item, session, lang, open, onReport }: { item: ReportItem; session: string; lang: string; open: boolean; onReport: (r: ReportData) => void }) {
  const { busy, error, run } = useAction();
  return (
    <li className="card pair">
      <div className="top"><h3 lang={item.text_local ? lang : "en"}>{item.text_local ?? item.text}</h3>{TELLING.has(item.label) && <Verdict label={item.label} />}</div>
      <div className={item.excerpt ? "sides" : undefined}>
        {item.excerpt && <div><small>You said</small><p>{item.excerpt}</p></div>}
        {item.excerpt ? <div><small>The book says</small><Quote text={item.quote} page={item.page_no} /></div> : <Quote text={item.quote} page={item.page_no} />}
      </div>
      {item.note && <p>{item.note}</p>}
      {open ? (
        <details>
          <summary className="small pencil">Cogni is wrong</summary>
          <div className="choices" role="group" aria-label="What is right?">
            {CHOICES.filter((c) => c !== item.label).map((c) => <button key={c} type="button" disabled={busy} onClick={() => run(async () => onReport(await api.override(item.verdict_id, c)))}>{SAY[c] ?? VERDICTS[c].text}</button>)}
            <button type="button" disabled={busy} onClick={() => run(async () => { await api.deleteIdea(item.idea_id); onReport(await api.report(session)); })}>This idea is wrong. Drop it</button>
          </div>
          <Failure message={error} />
        </details>
      ) : item.source === "override" && <p className="small pencil">Your verdict.</p>}
    </li>
  );
}

function Transcript({ report, onStatus }: { report: ReportData; onStatus: (s: Status) => void }) {
  const [text, setText] = useState<string>();
  const { busy, error, run } = useAction();
  return (
    <section className="card section">
      <h2>What Cogni heard</h2>
      {text === undefined ? <>
        <p className="reading">{report.transcript}</p>
        {report.state === "sealing" && <div><button type="button" onClick={() => setText(report.transcript ?? "")}>Fix my words</button></div>}
      </> : (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onStatus(await api.fixTranscript(report.id, text)); setText(undefined); }); }}>
          <label className="field"><span className="sr">Your words</span><textarea required maxLength={6000} value={text} onChange={(e) => setText(e.target.value)} /><Room text={text} max={6000} /></label>
          <div className="row"><button className="primary" disabled={busy || !text.trim()}>{busy ? "Saving…" : "Save and check again"}</button><button type="button" className="quiet" onClick={() => setText(undefined)}>Leave it</button></div>
          <Failure message={error} />
        </form>
      )}
    </section>
  );
}

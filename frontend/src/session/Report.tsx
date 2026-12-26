import { Suspense, lazy, useState } from "react";
import { Axo } from "../axo";
import { type Label, type Me, type Report as ReportData, type ReportItem, type Status, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Link } from "../lib/router";
import { Failure, Icon, Quote, VERDICTS, Verdict } from "../ui";
import { Pages } from "./Pages";
import { Seal } from "./Seal";
import { Student } from "./Student";

const Trace = lazy(() => import("./Trace"));
const CHOICES: Label[] = ["recalled", "partial", "contradicted", "absent"];

interface Props { me: Me; report: ReportData; status: Status; onReport: (r: ReportData) => void; onStatus: (s: Status) => void }

export function Report({ me, report, status, onReport, onStatus }: Props) {
  const [showing, setShowing] = useState(false);
  const { state, items, verified_pages: verified, logged_pages: logged, hidden_count: hidden } = report;
  const ordered = [...items].sort((a, b) => Number(b.excerpt !== null) - Number(a.excerpt !== null) || a.page_no - b.page_no); // what was said, then what wasn't
  const student = <Student report={report} status={status} onStatus={onStatus} />;
  const beside = items.length > 0 && (
    <section className="section" aria-labelledby="beside">
      <div><h2 id="beside">Your words beside the page</h2><p className="pencil small">Checked against {verified === logged ? "every page" : `${verified} of the ${logged} pages`} you read.{hidden > 0 && ` ${hidden === 1 ? "One idea waits" : `${hidden} ideas wait`} until you've had a go at Axo's questions.`}</p></div>
      <ol className="pairs">{ordered.map((i) => <Pair key={i.idea_id} item={i} lang={me.speak_lang} open={state !== "sealed"} onReport={onReport} />)}</ol>
    </section>
  );
  const heard = report.transcript && <Transcript report={report} status={status} onStatus={onStatus} />;
  return (
    <>
      {state === "sealed" ? <>
        <Finished report={report} />
        {(beside || heard) && <details><summary>See this session again</summary><div className="section" style={{ paddingTop: "1.25rem", gap: "1.75rem" }}>{beside}{report.questions.length > 0 && student}{heard}</div></details>}
      </> : <>
        {(items.length > 0 || hidden > 0) && <Tally items={ordered} hidden={hidden} />}
        {status.step === "no_verdicts" && <p>{status.progress_msg}</p>}
        {!verified && <p>No page photos were checked, so there is nothing to compare your words with. They're saved as you said them.</p>}
        {state === "probing" && student}
        {beside}
        {state === "sealing" && !verified && !me.is_demo && <section className="card section"><h2>Want it checked?</h2><Pages id={report.id} from={report.page_from} to={report.page_to} status={status} onStatus={onStatus} /></section>}
        {state === "sealing" && <Seal report={report} onSealed={onReport} />}
        {state === "sealing" && report.questions.length > 0 && student}
        {heard}
      </>}
      <div><button type="button" onClick={() => setShowing(true)}>Show the working</button></div>
      {showing && <Suspense><Trace id={report.id} onClose={() => setShowing(false)} /></Suspense>}
    </>
  );
}

/** One circle an idea, filling in one after the other. */
const Tally = ({ items, hidden }: { items: ReportItem[]; hidden: number }) => (
  <ul className="tally">
    {items.map((i, n) => <li key={i.idea_id} className={VERDICTS[i.label].look} style={{ "--n": n } as React.CSSProperties} title={VERDICTS[i.label].text}><Icon name={VERDICTS[i.label].icon} /><span className="sr">{VERDICTS[i.label].text}</span></li>)}
    {Array.from({ length: hidden }, (_, n) => <li key={n} className="hidden-idea" style={{ "--n": items.length + n } as React.CSSProperties} title="Waiting for Axo's question"><Icon name="unsure" /><span className="sr">Waiting for Axo's question</span></li>)}
  </ul>
);

function Finished({ report }: { report: ReportData }) {
  const { library, spark } = report;
  const next = library && library.sitting < library.sittings ? library.sitting + 1 : undefined;
  return (
    <>
      <section className="field-card finished">
        <Axo mood="happy" size={180} />
        <p className="keepsake">{report.takeaway}</p>
        <p className="small">Axo will read this back to you next time.</p>
      </section>
      {spark && (
        <section className="card section"><h2>{spark.relation === "agrees" ? "You've met this idea before" : "Two of your books disagree"}</h2>
          <p>{spark.line}</p><blockquote>{spark.text} <cite>{spark.book_title}</cite></blockquote></section>
      )}
      <section className="card next-up">
        {report.open_question && <div><p className="pencil small">Still open</p><h2>{report.open_question}</h2></div>}
        {report.action_line && <p><span className="pencil">You said you'd</span> {report.action_line}</p>}
        <div className="row" style={{ flexWrap: "wrap" }}>
          {next && <Link to={`/read/${library!.slug}/${next}`} className="button primary big">Read part {next}</Link>}
          {library && !next && <Link to="/shelf" className="button primary big">You finished it. Pick the next one</Link>}
          <Link to="/" className={library ? "button quiet" : "button primary big"}>{next ? "That's enough for today" : "Back to Today"}</Link>
        </div>
      </section>
    </>
  );
}

function Pair({ item, lang, open, onReport }: { item: ReportItem; lang: string; open: boolean; onReport: (r: ReportData) => void }) {
  const { busy, error, run } = useAction();
  return (
    <li className="card pair">
      <div className="top"><h3 lang={item.text_local ? lang : "en"}>{item.text_local ?? item.text}</h3><Verdict label={item.label} /></div>
      <div className={item.excerpt ? "sides" : undefined}>
        {item.excerpt && <div><small>You</small><p>{item.excerpt}</p></div>}
        {item.excerpt ? <div><small>The page</small><Quote text={item.quote} page={item.page_no} /></div> : <Quote text={item.quote} page={item.page_no} />}
      </div>
      {item.note && <p>{item.note}</p>}
      {open ? (
        <details>
          <summary className="small pencil">Cogni is wrong</summary>
          <div className="choices" role="group" aria-label="What is the right verdict?">
            {CHOICES.filter((c) => c !== item.label).map((c) => <button key={c} type="button" disabled={busy} onClick={() => run(async () => onReport(await api.override(item.verdict_id, c)))}>{VERDICTS[c].text}</button>)}
          </div>
          <Failure message={error} />
        </details>
      ) : item.source === "override" && <p className="small pencil">Your verdict.</p>}
    </li>
  );
}

function Transcript({ report, status, onStatus }: { report: ReportData; status: Status; onStatus: (s: Status) => void }) {
  const [text, setText] = useState<string>();
  const { busy, error, run } = useAction();
  const canFix = (report.state === "probing" || report.state === "sealing") && status.step !== "student_thinking" && !report.questions.some((q) => q.answer);
  return (
    <section className="card section">
      <h2>What I heard</h2>
      {text === undefined ? <>
        <p className="reading">{report.transcript}</p>
        {canFix && <div><button type="button" onClick={() => setText(report.transcript ?? "")}>Fix what I heard</button></div>}
      </> : (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onStatus(await api.fixTranscript(report.id, text)); setText(undefined); }); }}>
          <label className="field"><span className="sr">Your words</span><textarea required maxLength={6000} value={text} onChange={(e) => setText(e.target.value)} /></label>
          <div className="row"><button className="primary" disabled={busy || !text.trim()}>{busy ? "Saving…" : "Save and check again"}</button><button type="button" className="quiet" onClick={() => setText(undefined)}>Leave it</button></div>
          <Failure message={error} />
        </form>
      )}
    </section>
  );
}

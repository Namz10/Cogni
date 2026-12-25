import { Suspense, lazy, useState } from "react";
import { type Label, type Me, type Report as ReportData, type ReportItem, type Status, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Link } from "../lib/router";
import { Failure, Quote, VERDICTS, Verdict } from "../ui";
import { Pages } from "./Pages";
import { Seal } from "./Seal";
import { Student } from "./Student";

const Trace = lazy(() => import("./Trace"));
const CHOICES: Label[] = ["recalled", "partial", "contradicted", "absent"];

interface Props { me: Me; report: ReportData; status: Status; onReport: (r: ReportData) => void; onStatus: (s: Status) => void }

export function Report({ me, report, status, onReport, onStatus }: Props) {
  const [showing, setShowing] = useState(false);
  const open = report.state !== "sealed";
  const ordered = [...report.items].sort((a, b) => Number(b.excerpt !== null) - Number(a.excerpt !== null) || a.page_no - b.page_no); // what was said, then what wasn't
  return (
    <>
      {status.step === "no_verdicts" && <p>{status.progress_msg}</p>}
      {report.verified_pages > 0
        ? <p>Checked against {report.verified_pages === report.logged_pages ? "every page" : `${report.verified_pages} of the ${report.logged_pages} pages`} you logged.{report.hidden_count > 0 && ` ${report.hidden_count === 1 ? "One idea is" : `${report.hidden_count} ideas are`} held back until you've had a go at the student's questions.`}</p>
        : <p>No page photos were checked, so there is nothing to compare your words with. They're saved as you said them.</p>}

      {(report.questions.length > 0 || report.state === "probing") && <Student report={report} status={status} onStatus={onStatus} />}

      {report.items.length > 0 && (
        <section aria-label="Your words beside the page">
          <div className="pairs-head pencil small"><span>What you said</span><span>What the page says</span></div>
          <ol className="pairs">{ordered.map((i) => <Pair key={i.idea_id} item={i} lang={me.speak_lang} open={open} onReport={onReport} />)}</ol>
        </section>
      )}

      {report.transcript && <Transcript report={report} status={status} onStatus={onStatus} />}

      {open && !report.verified_pages && status.state === "sealing" && !me.is_demo && (
        <section className="section"><h2>Want it checked?</h2><Pages id={report.id} from={report.page_from} to={report.page_to} status={status} onStatus={onStatus} /></section>
      )}

      {report.state === "sealing" && <Seal report={report} onSealed={onReport} />}
      {!open && (
        <section className="section stack">
          <h2>What you're taking with you</h2>
          <p className="reading">{report.takeaway}</p>
          {report.action_line && <p><span className="pencil">You'll do:</span> {report.action_line}</p>}
          {report.open_question && <p><span className="pencil">Still wondering:</span> {report.open_question}</p>}
          <Link to="/" className="button primary">Back to Today</Link>
        </section>
      )}

      <div><button type="button" onClick={() => setShowing(true)}>Show the working</button></div>
      {showing && <Suspense><Trace id={report.id} onClose={() => setShowing(false)} /></Suspense>}
    </>
  );
}

function Pair({ item, lang, open, onReport }: { item: ReportItem; lang: string; open: boolean; onReport: (r: ReportData) => void }) {
  const { busy, error, run } = useAction();
  return (
    <li className="pair">
      <div>
        {item.excerpt ? <p className="said">{item.excerpt}</p> : <p className="unsaid">{item.label === "absent" ? "This one didn't come up." : item.label === "could_not_answer" ? "You didn't have this one yet." : "I couldn't find the exact words."}</p>}
        {item.note && <p className="small" style={{ marginTop: "0.75rem" }}>{item.note}</p>}
      </div>
      <Verdict label={item.label} />
      <div>
        <p className="idea" lang={item.text_local ? lang : "en"}>{item.text_local ?? item.text}</p>
        <Quote text={item.quote} page={item.page_no} />
      </div>
      {open && (
        <footer>
          <details>
            <summary className="small pencil">Cogni is wrong</summary>
            <div className="choices" role="group" aria-label="What is the right verdict?">
              {CHOICES.filter((c) => c !== item.label).map((c) => <button key={c} type="button" disabled={busy} onClick={() => run(async () => onReport(await api.override(item.verdict_id, c)))}>{VERDICTS[c].text}</button>)}
            </div>
            <Failure message={error} />
          </details>
        </footer>
      )}
      {!open && item.source === "override" && <footer className="small pencil">Your verdict.</footer>}
    </li>
  );
}

function Transcript({ report, status, onStatus }: { report: ReportData; status: Status; onStatus: (s: Status) => void }) {
  const [text, setText] = useState<string>();
  const { busy, error, run } = useAction();
  const canFix = (report.state === "probing" || report.state === "sealing") && status.step !== "student_thinking" && !report.questions.some((q) => q.answer);
  return (
    <section className="section">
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

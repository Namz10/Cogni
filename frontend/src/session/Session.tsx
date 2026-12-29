import { useCallback, useEffect, useRef, useState } from "react";
import { Tembo } from "../tembo";
import { type Me, type Report as ReportData, type Status, api } from "../lib/api";
import { messageOf } from "../lib/hooks";
import { SAMPLE, placeName } from "../lib/plan";
import { sums } from "../lib/results";
import { Link, smoothly } from "../lib/router";
import { WrongPages, check } from "../screens/After";
import { Bones, Busy, Failure, Icon, Page } from "../ui";
import { Pages } from "./Pages";
import { Report } from "./Report";
import { Retell } from "./Retell";

const WAITING = new Set<Status["step"]>(["reading_pages", "finding_ideas", "transcribing", "judging"]);
const isMoving = (s: Status) => WAITING.has(s.step) || (s.retold && (s.state === "logged" || s.state === "retelling"));

/** The server does one step of work per poll, so polling is what moves a session along. */
function useStatus(id: string) {
  const [status, setStatus] = useState<Status>();
  const [error, setError] = useState<string>();
  const [turn, setTurn] = useState(0);
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let current = true;
    const poll = async () => {
      let wait = 1500;
      try {
        const next = await api.status(id);
        if (!current) return;
        setStatus(next);
        setError(undefined);
        if (!isMoving(next)) return;
      } catch (e) {
        if (!current) return;
        setError(messageOf(e));
        wait = 5000;
      }
      timer = setTimeout(poll, wait);
    };
    void poll();
    return () => { current = false; clearTimeout(timer); };
  }, [id, turn]);
  const update = useCallback((next: Status) => { setStatus(next); if (isMoving(next)) setTurn((n) => n + 1); }, []);
  return { status, error, update };
}

const STEPS = ["Pages", "Say it", "See what stuck"];

/** Where in the three steps this check is, and the way out. Nothing is lost by leaving. */
export const Steps = ({ at }: { at: number }) => (
  <div className="steps-bar">
    <Link to="/" className="button round quiet" aria-label="Leave. Your place is saved." style={{ margin: 0 }}><Icon name="close" /></Link>
    <ol>{STEPS.map((name, i) => <li key={name} className={i < at ? "done" : i === at ? "now" : ""} aria-current={i === at ? "step" : undefined}>{name}</li>)}</ol>
  </div>
);

const LATER = "cogni-later-"; // this tab remembers who chose to talk first and photograph later

export function Session({ id, me }: { id: string; me: Me }) {
  const { status, error, update } = useStatus(id);
  const [report, setReport] = useState<ReportData>();
  const [reportError, setReportError] = useState<string>();
  const [adding, setAdding] = useState<boolean>(); // the pages step, asked for or left on purpose
  const unready = !!report?.library && status?.state === "logged" && !status.ideas_count && !status.retold; // opened by its address, without choosing the check first
  const asked = useRef(false);
  useEffect(() => {
    if (!unready || asked.current) return;
    asked.current = true;
    check(id).then(update, (e: unknown) => setReportError(messageOf(e)));
  }, [unready, id, update]);
  const key = status && `${status.state} ${status.step} ${status.ideas_count}`;
  useEffect(() => {
    if (!key) return;
    let current = true;
    // The next stage arrives as one move, not as a flash of half a screen.
    api.report(id).then((r) => { if (current) smoothly(() => { setReport(r); setReportError(undefined); }); }, (e: unknown) => { if (current) setReportError(messageOf(e)); });
    return () => { current = false; };
  }, [id, key]);

  if (!status || !report) return <Page title="Check my memory" before={<Steps at={1} />}><Failure message={error ?? reportError} />{!error && !reportError && <Bones label="Opening your check." heights={["4rem", "18rem"]} />}</Page>;
  const range = report.page_from === report.page_to ? `page ${report.page_from}` : `pages ${report.page_from} to ${report.page_to}`;
  const telling = !status.retold && ["logged", "capturing", "retelling"].includes(status.state);
  const reported = ["sealing", "sealed"].includes(status.state) && ["sealing", "sealed"].includes(report.state);

  const untouched = status.state === "logged" && !status.clips && !report.library; // nothing was made of these pages yet
  const canAdd = telling && !me.is_demo && !report.library;
  const pages = canAdd && (adding ?? (status.step === "idle" && !status.clips && !sessionStorage.getItem(LATER + id)));
  const show = (on: boolean) => { if (!on) sessionStorage.setItem(LATER + id, "1"); smoothly(() => setAdding(on)); scrollTo({ top: 0, behavior: "instant" }); };
  const about = <p className="pencil"><cite>{report.book_title}</cite>, {report.library ? placeName(report.library.place, report.library.sitting, report.library.sittings).replace(/^Part /, "part ") : range}{report.hunt_question && <>. Looking for: {report.hunt_question}</>}</p>;
  if (pages) {
    return (
      <Page key="pages" title="Show Cogni the pages" before={<Steps at={0} />}>
        {about}
        <Failure message={error} />
        <section className="field-card section">
          <p>Your words will be checked against these.</p>
          {(status.retake_request || status.step === "no_source") && <p><strong>{status.progress_msg}</strong></p>}
          <Pages from={report.page_from} to={report.page_to} retake={status.retake_request} send={async (...sent) => { update(await api.sendPages(id, ...sent)); show(false); }} />
          <div className="row" style={{ gap: "1.25rem" }}><button type="button" className="quiet" onClick={() => show(false)}>I'll add them later</button>{untouched && <WrongPages id={id} />}</div>
        </section>
      </Page>
    );
  }
  return (
    <Page key={telling ? "tell" : reported ? report.state : "wait"} title={telling ? "Tell Tembo what you remember" : reported ? (report.state === "sealed" ? "Tembo will remember" : sums(report.items.map((i) => i.label)).title) : "Tembo is comparing"} before={<Steps at={telling ? 1 : reported && report.state === "sealed" ? 3 : 2} />}>
      {about}
      <Failure message={error ?? (telling ? reportError : undefined)} />
      {telling && <Retell id={id} sample={me.is_demo && report.library?.slug === SAMPLE.slug && report.library.sitting === SAMPLE.part} status={status} onStatus={update} onAddPages={canAdd ? () => show(true) : undefined} />}
      {untouched && <div><WrongPages id={id} /></div>}
      {!telling && !reported && (
        <div className="field-card waiting" role="status"><Tembo mind="thinking" size={150} /><Busy /><p className="reading">{status.progress_msg}</p><p className="small">You can leave. It carries on when you come back.</p></div>
      )}
      {reported && <Report me={me} report={report} status={status} onReport={(r) => smoothly(() => setReport(r))} onStatus={update} />}
    </Page>
  );
}

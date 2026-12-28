import { useCallback, useEffect, useRef, useState } from "react";
import { Tembo } from "../tembo";
import { type Me, type Report as ReportData, type Status, api } from "../lib/api";
import { messageOf, useLoad } from "../lib/hooks";
import { placeName } from "../lib/plan";
import { Link, go, smoothly } from "../lib/router";
import { check } from "../screens/After";
import { Bones, Busy, Failure, Icon, Page, ThemeSwitch, plural } from "../ui";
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

const OPENED = "cogni-opened-"; // and who has read the sample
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
  if (telling && me.is_demo && !report.library && !sessionStorage.getItem(OPENED + id) && status.step !== "say_again" && !status.clips) return <SamplePages from={report.page_from} onClose={() => { sessionStorage.setItem(OPENED + id, "1"); go(`/after/${id}`, { replace: true }); }} />;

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
          <div><button type="button" className="quiet" onClick={() => show(false)}>I'll add them later</button></div>
        </section>
      </Page>
    );
  }
  return (
    <Page key={telling ? "tell" : reported ? report.state : "wait"} title={telling ? "Tell Tembo what you remember" : reported ? heading(report) : "Tembo is comparing"} before={<Steps at={telling ? 1 : reported && report.state === "sealed" ? 3 : 2} />}>
      {about}
      <Failure message={error ?? (telling ? reportError : undefined)} />
      {telling && <Retell id={id} isDemo={me.is_demo && !report.library} status={status} onStatus={update} onAddPages={canAdd ? () => show(true) : undefined} />}
      {!telling && !reported && (
        <div className="field-card waiting" role="status"><Tembo mind="thinking" size={150} /><Busy /><p className="reading">{status.progress_msg}</p><p className="small">You can leave. It carries on when you come back.</p></div>
      )}
      {reported && <Report me={me} report={report} status={status} onReport={(r) => smoothly(() => setReport(r))} onStatus={update} />}
    </Page>
  );
}

function heading(r: ReportData): string {
  if (r.state === "sealed") return "Tembo will remember";
  const all = r.items.length;
  if (!all) return "In your own words";
  const count = (label: string) => r.items.filter((i) => i.label === label).length;
  const whole = count("recalled") + count("recalled_after_cue"), part = count("partial");
  if (whole === all) return all === 1 ? "You remembered it" : `You remembered all ${all} ideas`;
  if (whole) return `You remembered ${whole} of ${plural(all, "idea")}${part ? `, and part of ${part === 1 ? "another" : `${part} more`}` : ""}`;
  return part ? `You remembered part of ${plural(part, "idea")}` : "None of these came up this time";
}

/** Someone trying the sample hasn't read the book, so it opens first. */
function SamplePages({ from, onClose }: { from: number; onClose: () => void }) {
  const { data, error, reload } = useLoad(samplePages);
  return (
    <div className="reader">
      <div className="reader-bar"><Link to="/" className="button round quiet" aria-label="Leave the book" style={{ margin: 0 }}><Icon name="close" /></Link><span className="meter" style={{ visibility: "hidden" }} /><ThemeSwitch /></div>
      <main><article>
        <header><h1>Meditations, Book II</h1><p className="pencil small">Marcus Aurelius wrote these to himself, before facing the day. About a minute.</p></header>
        <Failure message={error} retry={reload} />
        {data?.map((p, i) => <div key={i} lang="en">{i > 0 && i < 2 && <p className="leaf-end">page {from + i}</p>}<p>{p}</p></div>)}
        <footer className="shut"><h2>That's both pages</h2><p>Close the book, then choose what to do with them.</p>
          <button type="button" className="primary big" onClick={onClose}>Close the book</button><p className="pencil small">Translated by George Long, 1862. In the public domain.</p></footer>
      </article></main>
    </div>
  );
}
const samplePages = async () => (await (await fetch("/sample-pages.txt")).text()).trim().split(/\n\s*\n/);

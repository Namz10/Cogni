import { useCallback, useEffect, useState } from "react";
import { Axo } from "../axo";
import { type Me, type Report as ReportData, type Status, api } from "../lib/api";
import { messageOf, useLoad } from "../lib/hooks";
import { Link, smoothly } from "../lib/router";
import { Bones, Failure, Icon, Page, ThemeSwitch, plural } from "../ui";
import { Report } from "./Report";
import { Retell } from "./Retell";

const WAITING = new Set<Status["step"]>(["reading_pages", "finding_ideas", "transcribing", "judging", "student_thinking"]);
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

const STEPS = ["Read", "Say", "Explain", "Keep"];

/** Where in the four steps this session is, and the way out. Nothing is lost by leaving. */
export const Steps = ({ at }: { at: number }) => (
  <div className="steps-bar">
    <Link to="/" className="button round quiet" aria-label="Leave. Your place is saved." style={{ margin: 0 }}><Icon name="close" /></Link>
    <ol>{STEPS.map((name, i) => <li key={name} className={i < at ? "done" : i === at ? "now" : ""} aria-current={i === at ? "step" : undefined}>{name}</li>)}</ol>
  </div>
);

export function Session({ id, me }: { id: string; me: Me }) {
  const { status, error, update } = useStatus(id);
  const [report, setReport] = useState<ReportData>();
  const [reportError, setReportError] = useState<string>();
  const [opened, setOpened] = useState(false); // someone trying the sample reads it first
  const key = status && `${status.state} ${status.step} ${status.ideas_count}`;
  useEffect(() => {
    if (!key) return;
    let current = true;
    // The next stage arrives as one move, not as a flash of half a screen.
    api.report(id).then((r) => { if (current) smoothly(() => { setReport(r); setReportError(undefined); }); }, (e: unknown) => { if (current) setReportError(messageOf(e)); });
    return () => { current = false; };
  }, [id, key]);

  if (!status || !report) return <Page title="Your session" before={<Steps at={1} />}><Failure message={error ?? reportError} />{!error && !reportError && <Bones label="Opening your session." heights={["4rem", "18rem"]} />}</Page>;
  const range = report.page_from === report.page_to ? `page ${report.page_from}` : `pages ${report.page_from} to ${report.page_to}`;
  const telling = !status.retold && ["logged", "capturing", "retelling"].includes(status.state);
  const reported = ["probing", "sealing", "sealed"].includes(status.state) && ["probing", "sealing", "sealed"].includes(report.state);
  const reading = telling && me.is_demo && !report.library && !opened && status.step !== "say_again" && !status.clips;
  if (reading) return <SamplePages from={report.page_from} onClose={() => { smoothly(() => setOpened(true)); scrollTo({ top: 0, behavior: "instant" }); }} />;

  const at = telling || !reported ? 1 : report.state === "probing" ? 2 : report.state === "sealing" ? 3 : 4;
  return (
    <Page key={telling ? "tell" : reported ? report.state : "wait"} title={telling ? "What stayed with you?" : reported ? heading(report) : "Listening back"} before={<Steps at={at} />}>
      <p className="pencil"><cite>{report.book_title}</cite>, {report.library ? `part ${report.library.sitting} of ${report.library.sittings}` : range}{report.hunt_question && <>. Looking for: {report.hunt_question}</>}</p>
      <Failure message={error} />
      {telling && <Retell id={id} from={report.page_from} to={report.page_to} isDemo={me.is_demo} checked={Boolean(report.library)} status={status} onStatus={update} />}
      {!telling && !reported && (
        <div className="field-card waiting" role="status"><Axo mood="thinking" size={210} /><p className="reading">{status.progress_msg}</p><p className="small">You can leave. It carries on when you come back.</p></div>
      )}
      {reported && <Report me={me} report={report} status={status} onReport={(r) => smoothly(() => setReport(r))} onStatus={update} />}
    </Page>
  );
}

function heading(r: ReportData): string {
  if (r.state === "sealed") return "That's yours now";
  const shown = r.items.length;
  if (!shown) return r.hidden_count ? "Axo has a question" : "In your own words";
  const kept = r.items.filter((i) => i.label === "recalled" || i.label === "recalled_after_cue").length;
  const partly = r.items.filter((i) => i.label === "partial").length;
  if (kept) return `You kept ${kept} of ${plural(shown + r.hidden_count, "idea")}${partly ? `, and part of ${partly === 1 ? "another" : `${partly} more`}` : ""}`;
  if (partly) return `You kept part of ${plural(partly, "idea")}`;
  return r.hidden_count ? "Axo wants to hear more" : "None of these came up this time";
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
        <footer className="shut"><Axo mood="curious" size={150} /><h2>So? What did he say?</h2><p>Close the book first. Axo hasn't read it, and wants it in your words.</p>
          <button type="button" className="primary big" onClick={onClose}>Close the book</button><p className="pencil small">Translated by George Long, 1862. In the public domain.</p></footer>
      </article></main>
    </div>
  );
}
const samplePages = async () => (await (await fetch("/sample-pages.txt")).text()).trim().split(/\n\s*\n/);

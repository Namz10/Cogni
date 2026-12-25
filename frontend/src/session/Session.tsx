import { useCallback, useEffect, useState } from "react";
import { type Me, type Report as ReportData, type Status, api } from "../lib/api";
import { messageOf } from "../lib/hooks";
import { Link } from "../lib/router";
import { Failure, Page, Working, plural } from "../ui";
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

export function Session({ id, me }: { id: string; me: Me }) {
  const { status, error, update } = useStatus(id);
  const [report, setReport] = useState<ReportData>();
  const [reportError, setReportError] = useState<string>();
  const key = status && `${status.state} ${status.step} ${status.ideas_count}`;
  useEffect(() => {
    if (!key) return;
    let current = true;
    api.report(id).then((r) => { if (current) { setReport(r); setReportError(undefined); } }, (e: unknown) => { if (current) setReportError(messageOf(e)); });
    return () => { current = false; };
  }, [id, key]);

  if (!status || !report) return <Page title="Your session"><Failure message={error ?? reportError} />{!error && !reportError && <Working>Opening your session.</Working>}</Page>;
  const range = report.page_from === report.page_to ? `page ${report.page_from}` : `pages ${report.page_from} to ${report.page_to}`;
  const telling = !status.retold && ["logged", "capturing", "retelling"].includes(status.state);
  const reported = ["probing", "sealing", "sealed"].includes(status.state);

  return (
    <Page key={telling ? "tell" : "report"} title={telling ? "What stayed?" : reported ? heading(report) : "Checking your words"}>
      <p className="pencil"><cite>{report.book_title}</cite>, {range}{report.hunt_question && <>. Looking for: {report.hunt_question}</>}</p>
      <Failure message={error} />
      {telling && <Retell id={id} from={report.page_from} to={report.page_to} isDemo={me.is_demo} status={status} onStatus={update} />}
      {!telling && !reported && <>
        <Working>{status.progress_msg}</Working>
        <p className="pencil">You can close this. It carries on when you come back, from <Link to="/">Today</Link>.</p>
      </>}
      {reported && <Report me={me} report={report} status={status} onReport={setReport} onStatus={update} />}
    </Page>
  );
}

function heading(r: ReportData): string {
  const shown = r.items.length;
  if (!shown) return r.state === "sealed" ? "Sealed" : r.hidden_count ? "A question first" : "In your own words";
  const kept = r.items.filter((i) => i.label === "recalled" || i.label === "recalled_after_cue").length;
  const partly = r.items.filter((i) => i.label === "partial").length;
  if (kept) return `You kept ${kept} of ${plural(shown + r.hidden_count, "idea")}${partly ? `, and part of ${partly === 1 ? "another" : `${partly} more`}` : ""}.`;
  return partly ? `You kept part of ${plural(partly, "idea")}.` : "None of these came up this time.";
}

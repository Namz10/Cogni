import { useState } from "react";
import { BASE, type Report, type Status, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Failure, Listen, Working } from "../ui";
import { Dictate } from "./Recorder";

const MUTED = "cogni-muted";

/** A student who has heard only the reader's words. It asks; it never tells. */
export function Student({ report, status, onStatus }: { report: Report; status: Status; onStatus: (s: Status) => void }) {
  const [muted, setMuted] = useState(() => localStorage.getItem(MUTED) === "1");
  const { busy, error, run } = useAction();
  const asking = status.step === "your_turn";
  const waiting = report.questions.find((q) => q.answer === null);
  const mute = () => { localStorage.setItem(MUTED, muted ? "0" : "1"); setMuted(!muted); };

  return (
    <section className="section">
      <div className="head"><h2>Explain it to a student</h2>{report.state === "probing" && <button type="button" className="quiet small" aria-pressed={muted} onClick={mute}>{muted ? "Read questions aloud" : "Stop reading aloud"}</button>}</div>
      {report.state === "probing" && <p className="pencil">They haven't read the book. All they know is what you just said.</p>}
      <ol className="stack wide">
        {report.questions.filter((q) => q.answer !== null || !asking).map((q) => (
          <li key={q.turn}><p>{q.question}</p>{q.answer ? <p className="reading" style={{ marginTop: "0.25rem" }}>{q.answer}</p> : <p className="pencil">You left this one.</p>}</li>
        ))}
      </ol>
      {status.step === "student_thinking" && <Working>{status.progress_msg}</Working>}
      {asking && waiting && (
        <Answer key={waiting.turn} busy={busy} sessionId={report.id} onAnswer={(text, spoken) => run(async () => onStatus(await api.answer(report.id, waiting.turn, text, spoken ? "voice" : "typed")))}>
          <div className="stack" aria-live="polite">
            {waiting.understanding && <p className="pencil">{waiting.understanding}</p>}
            <p className="reading"><strong style={{ fontWeight: 560 }}>{waiting.question}</strong></p>
            <Listen src={`${BASE}/sessions/${report.id}/questions/${waiting.turn}/audio`} label="Hear it" auto={!muted} />
          </div>
        </Answer>
      )}
      {report.state === "probing" && <div className="row">
        {report.questions_planned > 0 && <span className="pencil small">Question {Math.min(report.questions.length || 1, report.questions_planned)} of up to {report.questions_planned}</span>}
        <button type="button" className="quiet" disabled={busy} onClick={() => run(async () => onStatus(await api.stopStudent(report.id)))}>That's enough questions</button>
      </div>}
      <Failure message={error} />
    </section>
  );
}

function Answer({ children, busy, sessionId, onAnswer }: { children: React.ReactNode; busy: boolean; sessionId: string; onAnswer: (text: string, spoken: boolean) => void }) {
  const [text, setText] = useState("");
  const [spoken, setSpoken] = useState(false);
  return (
    <form className="stack wide" onSubmit={(e) => { e.preventDefault(); onAnswer(text, spoken); }}>
      {children}
      <label className="field"><span>Your answer</span><textarea required maxLength={2000} rows={3} value={text} onChange={(e) => setText(e.target.value)} /></label>
      <div className="row"><button className="primary" disabled={busy || !text.trim()}>{busy ? "Checking…" : "Answer"}</button>
        <Dictate sessionId={sessionId} disabled={busy} onText={(t) => { setText((now) => (now ? `${now} ${t}` : t)); setSpoken(true); }} />
        <button type="button" className="quiet" disabled={busy} onClick={() => onAnswer("I don't know.", false)}>I don't know</button></div>
    </form>
  );
}

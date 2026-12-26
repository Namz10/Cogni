import { useState } from "react";
import { Axo } from "../axo";
import { BASE, type Report, type Status, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Failure, Listen } from "../ui";
import { Dictate } from "./Recorder";

const MUTED = "cogni-muted";

/** Axo has heard only the reader's words. It asks; it never tells. */
export function Student({ report, status, onStatus }: { report: Report; status: Status; onStatus: (s: Status) => void }) {
  const [muted, setMuted] = useState(() => localStorage.getItem(MUTED) === "1");
  const { busy, error, run } = useAction();
  const live = report.state === "probing";
  const thinking = status.step === "student_thinking";
  const asking = status.step === "your_turn";
  const waiting = report.questions.find((q) => q.answer === null);
  const past = report.questions.filter((q) => q.answer !== null || !asking);
  const mute = () => { localStorage.setItem(MUTED, muted ? "0" : "1"); setMuted(!muted); };

  return (
    <section className={live ? "field-card student" : "card student"}>
      <div><h2>{live ? "Explain it to Axo" : "What Axo asked"}</h2>{live && <p>Axo hasn't read the book. All it knows is what you just said.</p>}</div>
      {past.length > 0 && <ol className="turns">{past.map((q) => <li key={q.turn}><p>{q.question}</p>{q.answer ? <p className="mine">{q.answer}</p> : <p className="mine">(left open)</p>}</li>)}</ol>}
      {live && (thinking || (asking && waiting)) && (
        <div className="asks" aria-live="polite">
          <Axo mood={thinking ? "thinking" : "curious"} size={150} />
          <div className="bubble" key={thinking ? "thinking" : waiting!.turn}>
            {thinking ? <p>{status.progress_msg}</p> : <>
              {waiting!.understanding && <p className="pencil">{waiting!.understanding}</p>}
              <p className="question">{waiting!.question}</p>
              <Listen src={`${BASE}/sessions/${report.id}/questions/${waiting!.turn}/audio`} label="Hear it" auto={!muted} />
            </>}
          </div>
        </div>
      )}
      {asking && waiting && <Answer key={waiting.turn} busy={busy} sessionId={report.id} onAnswer={(text, spoken) => run(async () => onStatus(await api.answer(report.id, waiting.turn, text, spoken ? "voice" : "typed")))} />}
      {live && <div className="head" style={{ alignItems: "center" }}>
        <button type="button" className="quiet" disabled={busy} onClick={() => run(async () => onStatus(await api.stopStudent(report.id)))}>That's enough questions</button>
        <button type="button" className="quiet" aria-pressed={!muted} onClick={mute}>Read questions aloud: {muted ? "off" : "on"}</button>
      </div>}
      <Failure message={error} />
    </section>
  );
}

function Answer({ busy, sessionId, onAnswer }: { busy: boolean; sessionId: string; onAnswer: (text: string, spoken: boolean) => void }) {
  const [text, setText] = useState("");
  const [spoken, setSpoken] = useState(false);
  return (
    <form className="stack wide" onSubmit={(e) => { e.preventDefault(); onAnswer(text, spoken); }}>
      <label className="field"><span>Your answer</span><textarea required maxLength={2000} rows={2} style={{ minHeight: "4.5rem" }} value={text} onChange={(e) => setText(e.target.value)} /></label>
      <div className="row"><button className="primary" disabled={busy || !text.trim()}>{busy ? "Checking…" : "Tell Axo"}</button>
        <Dictate sessionId={sessionId} disabled={busy} onText={(t) => { setText((now) => (now ? `${now} ${t}` : t)); setSpoken(true); }} />
        <button type="button" className="quiet" style={{ marginInline: 0 }} disabled={busy} onClick={() => onAnswer("I don't know.", false)}>I don't know</button></div>
    </form>
  );
}

import { useState } from "react";
import { type Report, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Failure, Field } from "../ui";
import { Dictate } from "./Recorder";

export function Seal({ report, onSealed }: { report: Report; onSealed: (r: Report) => void }) {
  const [takeaway, setTakeaway] = useState("");
  const [action, setAction] = useState("");
  const [question, setQuestion] = useState(report.suggested_question ?? "");
  const { busy, error, run } = useAction();
  return (
    <section className="section">
      <h2>One sentence to keep</h2>
      <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onSealed(await api.seal(report.id, takeaway, action.trim() || null, question.trim() || null)); scrollTo(0, 0); }); }}>
        <Field label="What are you taking from this?" hint="At least six words, and yours rather than the book's. It's read back to you next time.">
          <textarea required maxLength={600} rows={3} value={takeaway} onChange={(e) => setTakeaway(e.target.value)} />
        </Field>
        <Dictate sessionId={report.id} disabled={busy} onText={(t) => setTakeaway((now) => (now ? `${now} ${t}` : t))} />
        <Field label="What will you do with it? (optional)" hint="It comes back in five days."><input maxLength={300} value={action} onChange={(e) => setAction(e.target.value)} /></Field>
        <Field label="What are you still wondering? (optional)" hint="A reason to open the book tomorrow."><input maxLength={300} value={question} onChange={(e) => setQuestion(e.target.value)} /></Field>
        <button className="primary big" style={{ justifySelf: "start" }} disabled={busy || !takeaway.trim()}>{busy ? "Sealing…" : "Seal this session"}</button>
        <Failure message={error} />
      </form>
    </section>
  );
}

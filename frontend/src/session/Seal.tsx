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
    <section className="field-card section" aria-labelledby="seal">
      <h2 id="seal">One sentence to keep</h2>
      <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onSealed(await api.seal(report.id, takeaway, action.trim() || null, question.trim() || null)); scrollTo({ top: 0, behavior: "instant" }); }); }}>
        <Field label="What are you taking from this?" hint="At least six words, and yours rather than the book's.">
          <textarea required maxLength={600} rows={3} style={{ minHeight: "5rem" }} value={takeaway} onChange={(e) => setTakeaway(e.target.value)} />
        </Field>
        <Dictate listen={(clip) => api.listen(clip, report.id)} disabled={busy} onText={(t) => setTakeaway((now) => (now ? `${now} ${t}` : t))} />
        <Field label="What are you still wondering? (optional)" hint="It'll be waiting for you next time."><input maxLength={300} value={question} onChange={(e) => setQuestion(e.target.value)} /></Field>
        <details><summary>Add something you'll do</summary><Field label="I'll…" hint="Cogni asks about it in five days."><input maxLength={300} value={action} onChange={(e) => setAction(e.target.value)} /></Field></details>
        <button className="primary big" style={{ justifySelf: "start" }} disabled={busy || !takeaway.trim()}>{busy ? "Keeping it…" : "Keep it"}</button>
        <Failure message={error} />
      </form>
    </section>
  );
}

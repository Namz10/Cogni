import { useState } from "react";
import { type Report, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Failure, Field } from "../ui";

/** The end of a check. Both lines are optional: nobody has to write anything to be done. */
export function Seal({ report, onSealed }: { report: Report; onSealed: (r: Report) => void }) {
  const [action, setAction] = useState("");
  const [question, setQuestion] = useState("");
  const { busy, error, run } = useAction();
  return (
    <section className="field-card section" aria-labelledby="seal">
      <h2 id="seal">Before you go</h2>
      <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => { onSealed(await api.seal(report.id, action.trim() || null, question.trim() || null)); scrollTo({ top: 0, behavior: "instant" }); }); }}>
        <Field label="What are you still wondering? (optional)" hint="It helps Cogni pick the question you come back to."><input maxLength={300} value={question} onChange={(e) => setQuestion(e.target.value)} /></Field>
        <details><summary>Add something you'll do</summary><Field label="I'll…" hint="Cogni asks about it in five days."><input maxLength={300} value={action} onChange={(e) => setAction(e.target.value)} /></Field></details>
        <button className="primary big" style={{ justifySelf: "start" }} disabled={busy}>{busy ? "One moment…" : "Done"}</button>
        <Failure message={error} />
      </form>
    </section>
  );
}

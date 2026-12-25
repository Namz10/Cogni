import { useCallback, useEffect, useRef } from "react";
import { type Label, api } from "../lib/api";
import { useLoad } from "../lib/hooks";
import { Failure, Icon, VERDICTS, Working, plural } from "../ui";

const WHO: Record<string, string> = { archivist: "Archivist, reads the page", listener: "Listener, writes down your words", examiner: "Examiner, compares them", student: "Student, asks" };
const percent = (p: number) => `${Math.round(p * 100)}%`;

export default function Trace({ id, onClose }: { id: string; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const { data: t, error } = useLoad(useCallback(() => api.trace(id), [id]));
  useEffect(() => { dialog.current?.showModal(); }, []);
  const waited = t?.calls.reduce((n, c) => n + c.calls, 0) ?? 0;
  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="working-title" onClick={(e) => { if (e.target === dialog.current) dialog.current.close(); }}>
      <div className="main">
        <div className="head"><h1 id="working-title" style={{ fontSize: "1.75rem" }}>The working</h1><button type="button" onClick={() => dialog.current?.close()}><Icon name="close" />Close</button></div>
        <Failure message={error} />
        {!t && !error && <Working>Fetching this session's record.</Working>}
        {t && <>
          <section className="section">
            <h2>All the student was given</h2>
            <p>This is the complete context sent to the student model. No page text, no ideas, no verdicts.</p>
            {t.student_contexts.length === 0 && <p className="pencil">The student hasn't asked anything in this session.</p>}
            {t.student_contexts.map((c) => c.sent
              ? <figure key={c.turn} className="field"><figcaption className="small pencil">Question {c.turn + 1}</figcaption><pre>{JSON.stringify(c.sent, null, 2)}</pre></figure>
              : <p key={c.turn} className="pencil">Question {c.turn + 1} was a fixed one: no model wrote it.</p>)}
          </section>
          <section className="section">
            <h2>How each verdict was reached</h2>
            <p>Prism scores every possible verdict. Code accepts the top one only if it clears a threshold, and otherwise says it can't tell.</p>
            <div className="scroll"><table>
              <thead><tr><th>Idea</th><th>Verdict</th><th className="right">Top score</th><th className="right">Needed</th></tr></thead>
              <tbody>{t.verdicts.map((v) => {
                const top = v.probabilities && Object.entries(v.probabilities).sort((a, b) => b[1] - a[1])[0];
                return <tr key={v.text}><td>{v.text}</td><td>{VERDICTS[v.label].text}{v.source === "override" && " (yours)"}</td>
                  <td className="right">{top ? <>{percent(top[1])}{top[0] !== v.label && <span className="pencil"> {VERDICTS[top[0] as Label]?.text ?? top[0]}</span>}</> : "–"}</td><td className="right">{v.threshold === null ? "–" : percent(v.threshold)}</td></tr>;
              })}</tbody>
            </table></div>
          </section>
          <section className="section">
            <h2>Steps</h2>
            {t.rejected_count > 0 && <p>{plural(t.rejected_count, "proposed idea")} thrown away because the page didn't back {t.rejected_count === 1 ? "it" : "them"} up.</p>}
            {t.keyterms.length > 0 && <p>Words from the book given to the listener: {t.keyterms.join(", ")}.</p>}
            <div className="scroll"><table><tbody>{t.steps.map((s, i) => <tr key={i}><th style={{ borderTop: "1px solid var(--rule)" }}>{WHO[s.agent] ?? s.agent}</th><td>{s.summary}</td></tr>)}</tbody></table></div>
          </section>
          <section className="section">
            <h2>Time and cost</h2>
            <p>{plural(waited, "call")} to Sarvam, about ₹{t.total_inr.toFixed(2)} at list prices.</p>
            <div className="scroll"><table>
              <thead><tr><th>Product</th><th>For</th><th className="right">Calls</th><th className="right">Typical time</th><th className="right">₹</th></tr></thead>
              <tbody>{t.calls.map((c) => <tr key={c.product + c.purpose}><td>{c.product}</td><td>{c.purpose.replaceAll("_", " ")}</td><td className="right">{c.calls}</td><td className="right">{c.median_ms === null ? "–" : `${(c.median_ms / 1000).toFixed(1)} s`}</td><td className="right">{c.est_inr.toFixed(3)}</td></tr>)}</tbody>
            </table></div>
          </section>
        </>}
      </div>
    </dialog>
  );
}

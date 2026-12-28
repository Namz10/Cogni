import { useState } from "react";
import { type Me, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { turnOff } from "../lib/push";
import { Confirm, Failure, Field, Page, ThemePicker } from "../ui";
import { LanguagePicker, timeZone } from "./Landing";

export function Settings({ me, onMe, onSignOut }: { me: Me; onMe: (me: Me) => void; onSignOut: () => void }) {
  const [draft, setDraft] = useState(me);
  const [saved, setSaved] = useState(false);
  const { busy, error, run } = useAction();
  const { busy: leaving, error: leaveError, run: leave } = useAction();
  const set = (changes: Partial<Me>) => { setSaved(false); setDraft({ ...draft, ...changes }); };
  const zones = [...new Set([timeZone(), me.tz, ...Intl.supportedValuesOf("timeZone")])];
  const number = (key: "floor_pages" | "goal_pages" | "review_cap", min: number, max: number) => (
    <input className="pages" type="number" inputMode="numeric" required min={min} max={max} value={draft[key] || ""} onChange={(e) => set({ [key]: e.target.valueAsNumber })} />
  );
  const save = () => run(async () => {
    const { id: _id, handle: _handle, is_demo: _demo, ...changes } = draft;
    const now = await api.updateMe(changes);
    onMe(now);
    setDraft(now);
    setSaved(true);
  });
  return (
    <Page title="Settings">
      <section className="card" style={{ maxWidth: "40rem" }}><ThemePicker /></section>
      <form className="card stack wide" style={{ maxWidth: "40rem", gap: "1.5rem" }} onSubmit={(e) => { e.preventDefault(); void save(); }}>
        <Field label="Your language" hint="Cogni writes and reads aloud in this one. You can speak in any."><LanguagePicker value={draft.speak_lang} onChange={(speak_lang) => set({ speak_lang })} /></Field>
        <div className="row" style={{ alignItems: "start" }}>
          <Field label="Pages that keep a day">{number("floor_pages", 1, 500)}</Field>
          <Field label="Pages you aim for">{number("goal_pages", 1, 500)}</Field>
          <Field label="Questions a day">{number("review_cap", 4, 20)}</Field>
        </div>
        <Field label="Time zone"><select value={draft.tz} onChange={(e) => set({ tz: e.target.value })}>{zones.map((z) => <option key={z}>{z}</option>)}</select></Field>
        <Field label="A new day starts at" hint="Read past midnight and it still counts for today."><select value={draft.day_cutoff_hours} onChange={(e) => set({ day_cutoff_hours: Number(e.target.value) })}>{[0, 1, 2, 3, 4, 5, 6].map((h) => <option key={h} value={h}>{h ? `${h} am` : "Midnight"}</option>)}</select></Field>
        <fieldset className="field"><legend>When ideas come back</legend>
          <div className="choices">
            <label><input type="radio" name="scheduler" checked={draft.scheduler === "fsrs"} onChange={() => set({ scheduler: "fsrs" })} />Fitted to your answers</label>
            <label><input type="radio" name="scheduler" checked={draft.scheduler === "ladder"} onChange={() => set({ scheduler: "ladder" })} />After 1, 5, 14 and 30 days</label>
          </div>
        </fieldset>
        <div className="row"><button className="primary" disabled={busy}>{busy ? "Saving…" : "Save"}</button><span role="status" className="pencil">{saved && "Saved."}</span></div>
        <Failure message={error} />
      </form>
      <section className="card stack" style={{ maxWidth: "40rem" }}>
        <h2>{me.is_demo ? "This is a sample account" : `Signed in as ${me.handle}`}</h2>
        {me.is_demo && <p>It's deleted a day after you started, and nothing here moves over. A free account keeps what you read from then on.</p>}
        <button type="button" disabled={leaving} onClick={() => leave(async () => { await turnOff(); await api.logout(); onSignOut(); })}>{me.is_demo ? "Leave the sample" : "Sign out"}</button>
        <Confirm label="Delete my account" sure="Delete everything now" busy={leaving} onConfirm={() => leave(async () => { await turnOff(); await api.deleteMe(); onSignOut(); })} />
        <Failure message={leaveError} />
      </section>
    </Page>
  );
}

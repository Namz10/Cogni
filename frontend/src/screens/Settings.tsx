import { type FormEvent, useEffect, useRef, useState } from "react";
import { BASE, type Me, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { turnOff } from "../lib/push";
import { Link } from "../lib/router";
import { Confirm, Failure, Field, Page, ThemePicker } from "../ui";
import { asName } from "./Home";
import { LanguagePicker, NameField, PasswordField, Promises, timeZone } from "./Landing";

/** The sample becomes an account, with everything in it. */
function KeepIt({ onMe }: { onMe: (me: Me) => void }) {
  const { busy, error, run } = useAction();
  const form = useRef<HTMLElement>(null);
  useEffect(() => { if (location.hash === "#keep") form.current?.querySelector("input")?.focus(); }, []);
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    void run(async () => onMe(await api.keepSample(String(data.get("username")), String(data.get("password")))));
  };
  return (
    <section ref={form} id="keep" className="solid sun section" style={{ maxWidth: "40rem" }}>
      <div><h2>Keep what you've read</h2><p>The sample is deleted a day after you started. Give it a name and a password, and it's your account, with everything in it.</p></div>
      <form className="stack wide" onSubmit={submit}>
        <NameField isNew />
        <PasswordField isNew />
        <Failure message={error} />
        <div><button className="primary big" disabled={busy}>{busy ? "One moment…" : "Keep it"}</button></div>
      </form>
    </section>
  );
}

export function Settings({ me, onMe, onSignOut }: { me: Me; onMe: (me: Me) => void; onSignOut: () => void }) {
  const [draft, setDraft] = useState(me);
  const [saved, setSaved] = useState(false);
  const [sampled] = useState(me.is_demo);
  const { busy, error, run } = useAction();
  const { busy: leaving, error: leaveError, run: leave } = useAction();
  const set = (changes: Partial<Me>) => { setSaved(false); setDraft({ ...draft, ...changes }); };
  const zones = [...new Set([timeZone(), me.tz, ...Intl.supportedValuesOf("timeZone")])].map((z) => [z, z.replace("Calcutta", "Kolkata").replaceAll("_", " ")] as const);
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
      {me.is_demo ? <KeepIt onMe={onMe} /> : sampled && <section className="solid sun section" style={{ maxWidth: "40rem" }} role="status"><div><h2>It's yours now, {asName(me.handle)}</h2><p>Your pages, ideas and talks are all here, and they stay. Next time, sign in with this name and your password.</p></div><div><Link to="/" className="button primary">Read on</Link></div></section>}
      <section className="card" style={{ maxWidth: "40rem" }}><ThemePicker /></section>
      <form className="card stack wide" style={{ maxWidth: "40rem", gap: "1.5rem" }} onSubmit={(e) => { e.preventDefault(); void save(); }}>
        <Field label="Your language" hint="Tembo, Lumen and Axo use this one. You can speak in any. Cogni's buttons are in English for now."><LanguagePicker value={draft.speak_lang} onChange={(speak_lang) => set({ speak_lang })} /></Field>
        <div className="row" style={{ alignItems: "start" }}>
          <Field label="Pages that keep a day" hint="Read these, and the day counts.">{number("floor_pages", 1, 500)}</Field>
          <Field label="Pages you aim for" hint="On a good day.">{number("goal_pages", 1, 500)}</Field>
          <Field label="Questions a day" hint="From Tembo, 4 to 20.">{number("review_cap", 4, 20)}</Field>
        </div>
        <Field label="Time zone"><select value={draft.tz} onChange={(e) => set({ tz: e.target.value })}>{zones.map(([z, name]) => <option key={z} value={z}>{name}</option>)}</select></Field>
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
        <h2>{me.is_demo ? "This is a sample account" : `Signed in as ${asName(me.handle)}`}</h2>
        <button type="button" disabled={leaving} onClick={() => leave(async () => { await turnOff(); await api.logout(); onSignOut(); })}>{me.is_demo ? "Leave the sample" : "Sign out"}</button>
        <a className="button quiet" href={`${BASE}/export.md`} download>Take your Memory with you (Markdown)</a>
        <Confirm label="Delete my account" sure="Delete everything now" busy={leaving} onConfirm={() => leave(async () => { await turnOff(); await api.deleteMe(); onSignOut(); })} />
        <Failure message={leaveError} />
      </section>
      <section className="card stack" style={{ maxWidth: "40rem" }}><h2>What happens to your voice, photos and words</h2><Promises /></section>
    </Page>
  );
}

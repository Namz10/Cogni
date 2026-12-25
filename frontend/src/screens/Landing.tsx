import { type FormEvent, useEffect, useState } from "react";
import { LANGUAGES, type Lang, type Me, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { Failure, Field, Verdict } from "../ui";

export const timeZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone;

function browserLanguage(): Lang {
  const codes = Object.keys(LANGUAGES) as Lang[];
  for (const wanted of navigator.languages) {
    const found = codes.find((c) => c.split("-")[0] === (wanted.split("-")[0] === "or" ? "od" : wanted.split("-")[0]));
    if (found) return found;
  }
  return "en-IN";
}

export const LanguagePicker = ({ value, onChange }: { value: Lang; onChange: (l: Lang) => void }) => (
  <select value={value} onChange={(e) => onChange(e.target.value as Lang)}>
    {Object.entries(LANGUAGES).map(([code, name]) => <option key={code} value={code}>{name}</option>)}
  </select>
);

export function Landing({ onSignIn }: { onSignIn: (me: Me) => void }) {
  const [lang, setLang] = useState(browserLanguage);
  const [form, setForm] = useState<"login" | "register">();
  const { busy, error, run } = useAction();

  useEffect(() => { document.title = "Cogni"; }, []);

  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const handle = String(data.get("username")).trim(), password = String(data.get("password"));
    void run(async () => onSignIn(form === "register" ? await api.register(handle, password, lang, timeZone()) : await api.login(handle, password)));
  };

  return (
    <main className="landing">
      <header><b>Cogni</b><button type="button" className="quiet" onClick={() => setForm("login")}>Sign in</button></header>
      <div className="hero">
        <div className="stack">
          <h1>Close the book.<br />Say what stayed.</h1>
          <p className="reading">Cogni compares what you say with the page you read, and shows you the sentence behind every verdict.</p>
          {form ? (
            <form className="stack wide" style={{ width: "min(24rem, 100%)" }} onSubmit={submit}>
              <Field label="Name" hint={form === "register" ? "3 to 30 letters or numbers. No email needed." : undefined}><input name="username" autoComplete="username" autoCapitalize="none" autoFocus required minLength={3} maxLength={30} pattern="[A-Za-z0-9_.\-]+" /></Field>
              <Field label="Password" hint={form === "register" ? "At least 8 characters. It can't be recovered, so keep it safe." : undefined}><input name="password" type="password" autoComplete={form === "register" ? "new-password" : "current-password"} required minLength={form === "register" ? 8 : 1} maxLength={200} /></Field>
              {form === "register" && <Field label="Talk to me in"><LanguagePicker value={lang} onChange={setLang} /></Field>}
              <button className="primary big" disabled={busy}>{busy ? "One moment…" : form === "register" ? "Make my account" : "Sign in"}</button>
              <div className="row"><button type="button" className="quiet" onClick={() => setForm(form === "register" ? "login" : "register")}>{form === "register" ? "I have an account" : "I'm new here"}</button><button type="button" className="quiet" onClick={() => setForm(undefined)}>Back</button></div>
            </form>
          ) : (
            <div className="stack">
              <Field label="Talk to me in"><LanguagePicker value={lang} onChange={setLang} /></Field>
              <button type="button" className="primary big" disabled={busy} onClick={() => run(async () => onSignIn(await api.demo(lang, timeZone())))}>{busy ? "Opening the book…" : "Try a 90-second sample"}</button>
              <p className="hint">No sign-up. Two pages of <cite>Meditations</cite> are ready for you, and the sample is deleted after a day.</p>
              <button type="button" className="quiet" onClick={() => setForm("register")}>Or start with your own book</button>
            </div>
          )}
          <Failure message={error} />
        </div>
        <figure className="leaf">
          <div className="line">
            <p>Begin the morning by saying to thyself, <mark>I shall meet with the busybody, the ungrateful, arrogant, deceitful, envious, unsocial.</mark></p>
            <div className="note"><Verdict label="recalled" /><p lang="hi">“आज मुझे busy body, ungrateful और arrogant लोग मिलेंगे”</p></div>
          </div>
          <div className="line">
            <p>For <mark>we are made for co-operation, like feet, like hands, like eyelids, like the rows of the upper and lower teeth.</mark></p>
            <div className="note"><Verdict label="absent" /><p className="pencil">Not a failure. It just wasn't said.</p></div>
          </div>
          <div className="line">
            <p><mark>All that is from the gods is full of providence.</mark> That which is from fortune is not separated from nature…</p>
            <div className="note"><Verdict label="contradicted" /><p lang="hi">“God से जो कुछ भी आता है उसमें कोई providence नहीं होती”</p></div>
          </div>
          <figcaption>Real verdicts from the sample: a retelling in Hindi and English, checked against <cite>Meditations</cite>, Book II.</figcaption>
        </figure>
      </div>
      <ol className="steps">
        <li><h2>Speak the way you think</h2><p>English, ten Indian languages, or a mix in one sentence. Names and terms from your pages help Cogni hear them right.</p></li>
        <li><h2>Explain it to someone who hasn't read it</h2><p>A student asks up to three questions. It's never shown the book, only your words, so it can't give the answer away.</p></li>
        <li><h2>Meet it again later</h2><p>What you kept comes back as a question just before you'd lose it. You answer first, then see the page.</p></li>
      </ol>
      <footer className="pencil small"><p>Speech, reading, judging and voices by Sarvam. Your ideas export as plain Markdown, and deleting your account deletes everything Cogni holds.</p></footer>
    </main>
  );
}

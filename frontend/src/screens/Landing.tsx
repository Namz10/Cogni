import { type FormEvent, useEffect, useState } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { LANGUAGES, type Lang, type Me, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { smoothly } from "../lib/router";
import { Failure, Field, Icon, ThemeSwitch, Verdict } from "../ui";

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

type Form = "login" | "register";

export function Landing({ onSignIn }: { onSignIn: (me: Me, to?: string) => void }) {
  const [lang, setLang] = useState(browserLanguage);
  const [form, setForm] = useState<Form>();
  const { busy, error, run } = useAction();
  useEffect(() => { document.title = "Cogni: read it, say it, keep it"; }, []);

  const show = (f?: Form) => smoothly(() => { setForm(f); scrollTo({ top: 0, behavior: "instant" }); });
  const sample = () => run(async () => {
    const me = await api.demo(lang, timeZone());
    const open = await api.today().then((t) => t.open_session, () => null); // straight to the page, not to a dashboard
    onSignIn(me, open ? `/session/${open.id}` : "/");
  });
  if (form) return <Join form={form} lang={lang} onLang={setLang} onForm={show} onSignIn={onSignIn} />;
  const start = <button type="button" className="primary big" disabled={busy} onClick={sample}>{busy ? "Opening the book…" : "Try it with two pages"}</button>;

  return (
    <main className="landing">
      <header className="landing-top">
        <span className="brand"><img src="/logo-small.webp" alt="" width="40" height="40" />Cogni</span>
        <span className="row"><ThemeSwitch /><button type="button" onClick={() => show("login")}>Sign in</button></span>
      </header>

      <section className="hero">
        <div className="stack">
          <h1>Read it.<br />Say it.<br />Keep it.</h1>
          <p className="lede">Two minutes with a good story. Then close the book and tell Axo, who has never read it, what stayed with you.</p>
          <div className="row">{start}<button type="button" className="big" disabled={busy} onClick={() => show("register")}>Make a free account</button></div>
          <p className="hint">No sign-up to try it. The sample is deleted after a day.</p>
          <Failure message={error} />
        </div>
        <img src="/logo.webp" alt="A reader with headphones at a laptop, with Axo the axolotl on the desk" width="720" height="720" fetchPriority="high" />
      </section>

      <section className="band" aria-labelledby="proof">
        <div className="stack"><h2 id="proof">You talk. The page answers.</h2>
          <p className="lede">Real results from the sample: a retelling in Hindi and English, checked against <cite>Meditations</cite>, Book II. Every verdict comes with the sentence that proves it.</p></div>
        <ul className="proof">
          <li className="card"><Verdict label="recalled" /><p className="reading" lang="hi">“आज मुझे busy body, ungrateful और arrogant लोग मिलेंगे”</p><p className="reading"><mark>I shall meet with the busybody, the ungrateful, arrogant, deceitful, envious, unsocial.</mark></p></li>
          <li className="card"><Verdict label="contradicted" /><p className="reading" lang="hi">“God से जो कुछ भी आता है उसमें कोई providence नहीं होती”</p><p className="reading"><mark>All that is from the gods is full of providence.</mark></p></li>
          <li className="card"><Verdict label="absent" /><p className="pencil">Nobody mentioned this one. That isn't forgetting, so it never counts against you.</p><p className="reading"><mark>we are made for co-operation, like feet, like hands, like eyelids</mark></p></li>
        </ul>
      </section>

      <section className="band night" aria-labelledby="axo">
        <div className="explain">
          <div className="stack"><h2 id="axo">Axo really hasn't read the book.</h2>
            <p className="lede">Axo gets your words, the title and one hint. Never the page, never the answer. So when Axo asks “why?”, it's because you left something out, and you get to work it out yourself.</p>
            <p className="pencil">You can open the exact message Axo was sent, after every session.</p></div>
          <Axo mood="curious" size={260} />
        </div>
        <div className="stack"><p className="pencil">Speak the way you think. Mixing languages in one sentence is fine.</p>
          <p className="tongues">{Object.entries(LANGUAGES).map(([code, name]) => <span key={code} lang={code === "od-IN" ? "or" : code.slice(0, 2)}>{name.split(" (")[0]}</span>)}</p></div>
      </section>

      <section className="band" aria-labelledby="books">
        <div className="stack"><h2 id="books">Start without a book in the house.</h2>
          <p className="lede">Four complete works are inside, cut into sittings of two or three minutes. Reading your own book? Cogni keeps you company, and photos of its pages get checked the same way.</p></div>
        <ul tabIndex={0} className="rail" aria-label="Books inside Cogni">
          <li className="book"><Cover title="The Speckled Band" author="Arthur Conan Doyle" slug="speckled-band" /></li>
          <li className="book"><Cover title="The Cabuliwallah" author="Rabindranath Tagore" slug="kabuliwala" /></li>
          <li className="book"><Cover title="बड़े घर की बेटी" author="प्रेमचंद" slug="bade-ghar-ki-beti" /></li>
          <li className="book"><Cover title="Meditations, Book II" author="Marcus Aurelius" slug="meditations-2" /></li>
        </ul>
      </section>

      <section className="band" aria-labelledby="back" style={{ paddingTop: 0 }}>
        <h2 id="back">A reason to open it tomorrow.</h2>
        <ul className="returns">
          <li><Axo mood="listening" /><p><strong>Your own recap.</strong> “Previously, in your words”, read aloud, with the question you left open.</p></li>
          <li><Axo mood="thinking" /><p><strong>Links between books.</strong> What you kept today, next to something you kept from another book.</p></li>
          <li><Axo mood="happy" /><p><strong>Ideas come back.</strong> As a question, a little before you'd lose them. You answer first, then see the page.</p></li>
          <li><Axo mood="asleep" /><p><strong>Rest is allowed.</strong> Two pages keep the day. Five days of reading earn a day off.</p></li>
        </ul>
      </section>

      <section className="landing-end">
        <h2>Two pages. That's the whole ask.</h2>
        {start}
      </section>
      <footer><p className="pencil small">Speech, reading, judging and voices by Sarvam. Your ideas export as plain Markdown, and deleting your account deletes everything Cogni holds.</p></footer>
    </main>
  );
}

function Join({ form, lang, onLang, onForm, onSignIn }: { form: Form; lang: Lang; onLang: (l: Lang) => void; onForm: (f?: Form) => void; onSignIn: (me: Me) => void }) {
  const { busy, error, run } = useAction();
  const isNew = form === "register";
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const handle = String(data.get("username")).trim(), password = String(data.get("password"));
    void run(async () => onSignIn(isNew ? await api.register(handle, password, lang, timeZone()) : await api.login(handle, password)));
  };
  return (
    <main className="join">
      <div className="card">
        <Axo mood={isNew ? "hello" : "happy"} size={150} />
        <h1>{isNew ? "Nice to meet you" : "Welcome back"}</h1>
        <form className="stack wide" onSubmit={submit}>
          <Field label="Name" hint={isNew ? "3 to 30 letters or numbers. No email needed." : undefined}><input name="username" autoComplete="username" autoCapitalize="none" autoFocus required minLength={3} maxLength={30} pattern="[A-Za-z0-9_.\-]+" /></Field>
          <Field label="Password" hint={isNew ? "At least 8 characters. It can't be recovered, so keep it safe." : undefined}><input name="password" type="password" autoComplete={isNew ? "new-password" : "current-password"} required minLength={isNew ? 8 : 1} maxLength={200} /></Field>
          {isNew && <Field label="Talk to me in" hint="You can still answer in any language."><LanguagePicker value={lang} onChange={onLang} /></Field>}
          <Failure message={error} />
          <button className="primary big" disabled={busy}>{busy ? "One moment…" : isNew ? "Make my account" : "Sign in"}</button>
        </form>
        <div className="head"><button type="button" className="quiet" onClick={() => onForm(undefined)}><Icon name="back" />Back</button><button type="button" className="quiet" onClick={() => onForm(isNew ? "login" : "register")}>{isNew ? "I have an account" : "I'm new here"}</button></div>
      </div>
    </main>
  );
}

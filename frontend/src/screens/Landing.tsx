import { type FormEvent, useEffect, useState } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { Tembo } from "../tembo";
import { Lumen } from "../lumen";
import { LANGUAGES, type Lang, type Me, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { SAMPLE } from "../lib/plan";
import { smoothly } from "../lib/router";
import { Failure, Field, Icon, ThemeSwitch } from "../ui";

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

const SHELF: [string, string, string?][] = [
  ["The Speckled Band", "Arthur Conan Doyle", "speckled-band"], ["बड़े घर की बेटी", "प्रेमचंद", "bade-ghar-ki-beti"], ["Pride and Prejudice", "Jane Austen"], ["The Cabuliwallah", "Rabindranath Tagore", "kabuliwala"],
  ["பொன்னியின் செல்வன்", "கல்கி"], ["Meditations, Book II", "Marcus Aurelius", "meditations-2"], ["Dracula", "Bram Stoker"],
];

/** What Cogni keeps and for how long. Every line here is something the code does. */
export const Promises = () => (
  <ul className="promises">
    <li>A recording is deleted once it's written down, and a photo once it's read. The page text goes when you finish a check, or after a day.</li>
    <li>What stays is yours: your ideas with one short quote each, the doubts you asked, and your talks. You can delete any of them.</li>
    <li>Speech, photos and questions are handled for Cogni by Sarvam, an AI company in India, under its own data terms.</li>
    <li>No email address, no ads, no trackers.</li>
    <li>You can take everything with you as a plain file. Deleting your account deletes all of it, at once.</li>
  </ul>
);

const Trio = () => <div className="trio" aria-hidden="true"><Lumen glow="lit" size={200} /><Tembo mind="proud" size={260} /><Axo mood="hello" size={210} /></div>;

type Form = "login" | "register";

export function Landing({ onSignIn }: { onSignIn: (me: Me, to?: string) => void }) {
  const [lang, setLang] = useState(browserLanguage);
  const [form, setForm] = useState<Form>();
  const { busy, error, run } = useAction();
  useEffect(() => { document.title = "Cogni: remember what you read"; }, []);

  const show = (f?: Form) => smoothly(() => { setForm(f); scrollTo({ top: 0, behavior: "instant" }); });
  const sample = () => run(async () => {
    onSignIn(await api.demo(lang, timeZone()), `/read/${SAMPLE.slug}/${SAMPLE.part}`); // straight to the page, not to a dashboard
  });
  if (form) return <Join key={form} form={form} lang={lang} onLang={setLang} onForm={show} onSignIn={onSignIn} />;

  return (
    <main className="landing">
      <header className="landing-top grape">
        <span className="brand"><img src="/logo-small.webp" alt="" width="40" height="40" />Cogni</span>
        <span className="row"><ThemeSwitch /><button type="button" onClick={() => show("login")}>Sign in</button></span>
      </header>

      <section className="hero grape">
        <div className="stack">
          <h1>Remember what you read. And finish the book.</h1>
          <p className="lede">Read in parts of a few minutes. Clear a doubt the moment it stops you, say what you remember, and leave with a question you'll want answered.</p>
          <div className="row"><button type="button" className="primary big" disabled={busy} onClick={() => show("register")}>Make a free account</button><button type="button" className="big" disabled={busy} onClick={sample}>{busy ? "Opening the book…" : "Read the first part now"}</button></div>
          <p className="small">Three minutes, no sign-up. It's deleted after a day, unless you keep it.</p>
          <Failure message={error} />
        </div>
        <div className="solid sun teaser"><Cover title="The Speckled Band" author="Arthur Conan Doyle" slug="speckled-band" />
          <div><p className="wonder">What could bring a young lady in a black veil to a stranger's door before breakfast?</p><p>The question at the end of part one of <cite>The Speckled Band</cite>. The next part takes two minutes.</p></div></div>
      </section>
      <section className="shelf-edge" aria-label="Books inside Cogni">
        <ul tabIndex={0} className="rail" aria-label="Some of the books inside Cogni">{SHELF.map(([title, author, slug]) => <li key={title} className="book"><Cover title={title} author={author} slug={slug} /></li>)}</ul>
        <p className="pencil">Free classics in English and nine Indian languages. Or bring the paper book you already have.</p>
      </section>

      <section className="band" aria-labelledby="what">
        <h2 id="what">Three companions for one book</h2>
        <ul className="three">
          <li className="solid of-lumen door"><Lumen glow="lit" size={124} /><div className="what"><h3>Ask Lumen</h3><p className="when">Clear a doubt</p><p>Stuck on a word or a hidden meaning? Lumen makes it simple, from the pages you've read. No spoilers.</p></div></li>
          <li className="solid of-tembo door"><Tembo mind="hello" size={124} /><div className="what"><h3>Tell Tembo</h3><p className="when">Check my memory</p><p>Say what you remember. Tembo shows what stuck, and what slipped away, in the book's own words.</p></div></li>
          <li className="solid of-axo door"><Axo mood="curious" size={124} /><div className="what"><h3>Talk to Axo</h3><p className="when">Just a chat</p><p>A curious friend who has never read your book. Tell the story, get asked things. Nothing is checked.</p></div></li>
        </ul>
      </section>

      <section className="band solid sun" aria-labelledby="back">
        <div className="explain">
          <div className="stack"><h2 id="back">Every part leaves you with a question</h2>
            <p className="lede">You stop at the end of a part. When you open Cogni again, one question about what comes next is waiting. The answer is a few minutes of reading away.</p>
            <p>Make a guess first, if you like. If the next part settles it, you see the line that does.</p></div>
          <div className="call"><p><strong>The Cabuliwallah left you a question</strong></p><p>Mini's mother can't stop worrying about the Cabuliwallah. How well do they really know him?</p></div>
        </div>
      </section>

      <section className="band solid of-lumen" aria-labelledby="ask">
        <div className="speaker"><Lumen glow="lit" size={150} /><div className="stack"><h2 id="ask">Ask Lumen</h2>
          <p className="lede">Tap the line that stopped you, or add a photo of the page. Ask in your own mix of languages. These are Lumen's real answers, four parts into <cite>Pride and Prejudice</cite>.</p></div></div>
        <ul className="proof two-up">
          <li className="card"><p className="pencil" lang="hi-Latn">Mrs Bennet ke nerves wali baat, Mr Bennet mazaak kar rahe hain kya?</p><p className="told" lang="hi-Latn">Haan, Mr. Bennet mazaak kar rahe hain. Mrs. Bennet jab bhi pareshan hoti hain, wo apne 'nerves' ki baat karti hain. Mr. Bennet ise seriously nahi lete.</p>
            <p className="reading"><mark>I have a high respect for your nerves. They are my old friends.</mark></p></li>
          <li className="card"><p className="pencil">Darcy seems rude. Is he secretly a good man?</p><p className="told">I only know the pages you've read, so I can't say what comes later. Ask me about anything on them.</p>
            <p className="pencil small">Lumen never gets the pages you haven't read.</p></li>
        </ul>
      </section>

      <section className="band solid of-tembo" aria-labelledby="check">
        <div className="speaker"><Tembo mind="proud" size={150} /><div className="stack"><h2 id="check">Tell Tembo</h2>
          <p className="lede">An elephant never forgets. Say what you read, and see it next to the page. This is a real result: part one of <cite>The Speckled Band</cite>, retold in Hindi and English.</p></div></div>
        <ul className="proof">
          <li className="card"><h3>You remembered</h3><p className="reading" lang="hi">“एक young lady Holmes से मिलने आई थी, और वो बहुत घबराई हुई थी”</p><p className="reading"><mark>a young lady has arrived in a considerable state of excitement, who insists upon seeing me</mark></p></li>
          <li className="card"><h3>You left out</h3><p className="pencil">This wasn't mentioned, so here is the line itself. Tembo asks about it later.</p><p className="reading"><mark>a promise of secrecy was made at the time</mark></p></li>
          <li className="card"><h3>The book says it differently</h3><p className="reading" lang="hi">“वो सफ़ेद कपड़ों में बैठी थी, और उसका चेहरा खुला था”</p><p className="reading"><mark>A lady dressed in black and heavily veiled, who had been sitting in the window</mark></p></li>
        </ul>
      </section>

      <section className="band solid of-axo" aria-labelledby="axo">
        <div className="explain">
          <div className="stack"><Axo mood="talking" size={200} /><h2 id="axo">Talk to Axo</h2>
            <p className="lede">No marks and no right answers. Tap once and talk. When you stop, Axo answers out loud, and asks the next thing it's curious about.</p></div>
          <div className="stack wide"><div className="said">
            <p className="mine">They fall in love that same night, which I find a bit silly.</p>
            <p className="axos">I can see why that feels rushed. Why do you think they fell so fast instead of taking it slow?</p>
            <p className="mine">Does it end well?</p>
            <p className="axos">I honestly don't know, I haven't read it. How do you imagine it ends given how rushed everything is?</p></div>
            <p className="small">Axo's real replies about <cite>Romeo and Juliet</cite>.</p></div>
        </div>
      </section>

      <section className="band" aria-labelledby="tongues"><h2 id="tongues">Speak the way you think</h2>
        <p className="lede">Mixing languages in one sentence is fine.</p>
        <p className="tongues">{Object.entries(LANGUAGES).map(([code, name]) => <span key={code} lang={code === "od-IN" ? "or" : code.slice(0, 2)}>{name.split(" (")[0]}</span>)}</p>
      </section>

      <section className="landing-end grape">
        <Trio />
        <h2>Read it. Say it. Keep it.</h2>
        <button type="button" className="primary big" disabled={busy} onClick={() => show("register")}>Make a free account</button>
      </section>
      <footer><details><summary>What happens to your voice, photos and words</summary><Promises /></details></footer>
    </main>
  );
}

const NAME = /^[\p{L}\p{M}\p{N}_. -]+$/u; // the same as Handle in backend/app/api/schemas.py

/** A name in any script. The browser's own complaint never says what is wrong, so this one does. */
export const NameField = ({ isNew }: { isNew: boolean }) => (
  <Field label="Name" hint={isNew ? "In any language, 2 to 30 letters. No email needed." : undefined}>
    <input name="username" autoComplete="username" autoCapitalize="none" autoFocus required minLength={isNew ? 2 : 1} maxLength={30}
      onChange={(e) => e.target.setCustomValidity(!isNew || !e.target.value.trim() || NAME.test(e.target.value.trim()) ? "" : "Use letters, numbers, spaces, dots and dashes.")} /></Field>
);

/** A password, with the rule said in Cogni's words and not in the browser's. */
export const PasswordField = ({ isNew }: { isNew: boolean }) => (
  <Field label="Password" hint={isNew ? "At least 8 characters. It can't be recovered, so keep it safe." : undefined}>
    <input name="password" type="password" autoComplete={isNew ? "new-password" : "current-password"} required maxLength={200}
      onChange={(e) => e.target.setCustomValidity(isNew && e.target.value && e.target.value.length < 8 ? "That's a little short. Use 8 characters or more." : "")} /></Field>
);

function Join({ form, lang, onLang, onForm, onSignIn }: { form: Form; lang: Lang; onLang: (l: Lang) => void; onForm: (f?: Form) => void; onSignIn: (me: Me) => void }) {
  const { busy, error, run, clear } = useAction();
  const isNew = form === "register";
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const handle = String(data.get("username")), password = String(data.get("password"));
    void run(async () => onSignIn(isNew ? await api.register(handle, password, lang, timeZone()) : await api.login(handle, password)));
  };
  return (
    <main className="join">
      <div className="card">
        <img src="/logo-small.webp" alt="" width="96" height="96" />
        <h1>{isNew ? "Make your account" : "Welcome back"}</h1>
        <form className="stack wide" onSubmit={submit} onInput={clear}>
          <NameField isNew={isNew} />
          <PasswordField isNew={isNew} />
          {isNew && <Field label="Your language" hint="You can still speak in any language."><LanguagePicker value={lang} onChange={onLang} /></Field>}
          <Failure message={error} />
          <button className="primary big" disabled={busy}>{busy ? "One moment…" : isNew ? "Make my account" : "Sign in"}</button>
        </form>
        <div className="head" style={{ alignItems: "center" }}><button type="button" className="quiet" onClick={() => onForm(undefined)}><Icon name="back" />Back</button><button type="button" className="quiet" onClick={() => onForm(isNew ? "login" : "register")}>{isNew ? "I have an account" : "I'm new here"}</button></div>
      </div>
    </main>
  );
}

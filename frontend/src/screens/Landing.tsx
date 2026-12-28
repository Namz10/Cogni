import { type FormEvent, useEffect, useState } from "react";
import { Axo } from "../axo";
import { Cover } from "../cover";
import { Gaju } from "../gaju";
import { Jugnu } from "../jugnu";
import { LANGUAGES, type Lang, type Me, api } from "../lib/api";
import { useAction } from "../lib/hooks";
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

const Trio = () => <div className="trio" aria-hidden="true"><Jugnu glow="lit" size={200} /><Gaju mind="proud" size={260} /><Axo mood="hello" size={210} /></div>;

type Form = "login" | "register";

export function Landing({ onSignIn }: { onSignIn: (me: Me, to?: string) => void }) {
  const [lang, setLang] = useState(browserLanguage);
  const [form, setForm] = useState<Form>();
  const { busy, error, run } = useAction();
  useEffect(() => { document.title = "Cogni: remember what you read"; }, []);

  const show = (f?: Form) => smoothly(() => { setForm(f); scrollTo({ top: 0, behavior: "instant" }); });
  const sample = () => run(async () => {
    const me = await api.demo(lang, timeZone());
    const open = await api.today().then((t) => t.open_session, () => null); // straight to the page, not to a dashboard
    onSignIn(me, open ? `/session/${open.id}` : "/");
  });
  if (form) return <Join form={form} lang={lang} onLang={setLang} onForm={show} onSignIn={onSignIn} />;

  return (
    <main className="landing">
      <header className="landing-top grape">
        <span className="brand"><img src="/logo-small.webp" alt="" width="40" height="40" />Cogni</span>
        <span className="row"><ThemeSwitch /><button type="button" onClick={() => show("login")}>Sign in</button></span>
      </header>

      <section className="hero grape">
        <div className="stack">
          <h1>Remember what you read. And finish the book.</h1>
          <p className="lede">Read in parts of a few minutes. Three friends clear your doubts, check what stuck, and leave you with a question you'll want answered.</p>
          <div className="row"><button type="button" className="primary big" disabled={busy} onClick={() => show("register")}>Make a free account</button><button type="button" className="big" disabled={busy} onClick={sample}>{busy ? "Opening the pages…" : "Try it with two pages"}</button></div>
          <p className="small">Trying it needs no sign-up. The sample is deleted after a day.</p>
          <Failure message={error} />
        </div>
        <Trio />
      </section>
      <section className="shelf-edge" aria-label="Books inside Cogni">
        <ul tabIndex={0} className="rail" aria-label="Some of the books inside Cogni">{SHELF.map(([title, author, slug]) => <li key={title} className="book"><Cover title={title} author={author} slug={slug} /></li>)}</ul>
        <p className="pencil">Free classics in English and nine Indian languages. Or bring the paper book you already have.</p>
      </section>

      <section className="band" aria-labelledby="what">
        <h2 id="what">Three friends, one book</h2>
        <ul className="three">
          <li className="solid of-jugnu door"><Jugnu glow="lit" size={124} /><div className="what"><p className="when">Clear a doubt</p><h3>Ask Jugnu</h3><p>Stuck on a word or a hidden meaning? Jugnu makes it simple, from the pages you've read. No spoilers.</p></div></li>
          <li className="solid of-gaju door"><Gaju mind="hello" size={124} /><div className="what"><p className="when">Check my memory</p><h3>Tell Gaju</h3><p>Say what you remember. Gaju shows what stuck, and what slipped away, in the book's own words.</p></div></li>
          <li className="solid of-axo door"><Axo mood="curious" size={124} /><div className="what"><p className="when">Just a chat</p><h3>Talk to Axo</h3><p>A curious friend who has never read your book. Tell the story, get asked things. Nothing is checked.</p></div></li>
        </ul>
      </section>

      <section className="band solid sun" aria-labelledby="back">
        <div className="explain">
          <div className="stack"><h2 id="back">Every part leaves you with a question</h2>
            <p className="lede">You stop at the end of a part. When you open Cogni again, one question about what comes next is waiting. The answer is a few minutes of reading away.</p>
            <p>Make a guess first, if you like. If the next part settles it, you see the line that does.</p></div>
          <div className="call"><p>Before you read on in <cite>The Speckled Band</cite></p><p><strong>Where did that low clear whistle come from at three in the morning?</strong></p></div>
        </div>
      </section>

      <section className="band solid of-jugnu" aria-labelledby="ask">
        <div className="speaker"><Jugnu glow="lit" size={150} /><div className="stack"><h2 id="ask">Ask Jugnu</h2>
          <p className="lede">Tap the line that stopped you, or add a photo of the page. Ask in your own mix of languages. These are Jugnu's real answers, four parts into <cite>Pride and Prejudice</cite>.</p></div></div>
        <ul className="proof two-up">
          <li className="card"><p className="pencil" lang="hi-Latn">Mrs Bennet ke nerves wali baat, Mr Bennet mazaak kar rahe hain kya?</p><p className="told" lang="hi-Latn">Haan, Mr. Bennet mazaak kar rahe hain. Mrs. Bennet jab bhi pareshan hoti hain, wo apne 'nerves' ki baat karti hain. Mr. Bennet ise seriously nahi lete.</p>
            <p className="reading"><mark>I have a high respect for your nerves. They are my old friends.</mark></p></li>
          <li className="card"><p className="pencil">Darcy seems rude. Is he secretly a good man?</p><p className="told">I only know the pages you've read, so I can't say what comes later. Ask me about anything on them.</p>
            <p className="pencil small">Jugnu never gets the pages you haven't read, or the name of the book.</p></li>
        </ul>
      </section>

      <section className="band solid of-gaju" aria-labelledby="check">
        <div className="speaker"><Gaju mind="proud" size={150} /><div className="stack"><h2 id="check">Tell Gaju</h2>
          <p className="lede">An elephant never forgets. Say what you read, and see it next to the page. This is a real result: two pages of <cite>Meditations</cite>, retold in Hindi and English.</p></div></div>
        <ul className="proof">
          <li className="card"><h3>You remembered</h3><p className="reading" lang="hi">“आज मुझे busy body, ungrateful और arrogant लोग मिलेंगे”</p><p className="reading"><mark>I shall meet with the busybody, the ungrateful, arrogant, deceitful, envious, unsocial.</mark></p></li>
          <li className="card"><h3>You left out</h3><p className="pencil">This wasn't mentioned, so here is the line itself. Gaju asks about it later.</p><p className="reading"><mark>we are made for co-operation, like feet, like hands, like eyelids</mark></p></li>
          <li className="card"><h3>The book says it differently</h3><p className="reading" lang="hi">“God से जो कुछ भी आता है उसमें कोई providence नहीं होती”</p><p className="reading"><mark>All that is from the gods is full of providence.</mark></p></li>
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
        <img src="/logo-small.webp" alt="" width="96" height="96" />
        <h1>{isNew ? "Make your account" : "Welcome back"}</h1>
        <form className="stack wide" onSubmit={submit}>
          <Field label="Name" hint={isNew ? "3 to 30 letters or numbers. No email needed." : undefined}><input name="username" autoComplete="username" autoCapitalize="none" autoFocus required minLength={3} maxLength={30} pattern="[A-Za-z0-9_.\-]+" /></Field>
          <Field label="Password" hint={isNew ? "At least 8 characters. It can't be recovered, so keep it safe." : undefined}><input name="password" type="password" autoComplete={isNew ? "new-password" : "current-password"} required minLength={isNew ? 8 : 1} maxLength={200} /></Field>
          {isNew && <Field label="Your language" hint="You can still speak in any language."><LanguagePicker value={lang} onChange={onLang} /></Field>}
          <Failure message={error} />
          <button className="primary big" disabled={busy}>{busy ? "One moment…" : isNew ? "Make my account" : "Sign in"}</button>
        </form>
        <div className="head"><button type="button" className="quiet" onClick={() => onForm(undefined)}><Icon name="back" />Back</button><button type="button" className="quiet" onClick={() => onForm(isNew ? "login" : "register")}>{isNew ? "I have an account" : "I'm new here"}</button></div>
      </div>
    </main>
  );
}

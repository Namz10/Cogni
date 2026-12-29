import { useEffect, useRef, useState } from "react";
import { Cover } from "../cover";
import { type Hook, type Today, api } from "../lib/api";
import { justArrived, onReturn, settled } from "../lib/arrival";
import { go } from "../lib/router";
import { Icon } from "../ui";

const LATE_MS = 2500; // by then they are reading Home or reaching for a button, and nothing may slide over it
const popped = new Set<string>(); // in this tab. The server remembers for good

/** The question waiting where they stopped. Written on the spot if it isn't ready, and put in front of them once, if they only just came. */
export function useHook(t: Today | undefined, wanted: boolean) {
  const [found, setFound] = useState<Hook | null>(null);
  const [asking, setAsking] = useState(false);
  const book = t?.active_book?.id, after = (t?.next_page ?? 1) - 1;
  const ready = t?.hook, need = wanted && !!book && after > 0 && !ready;
  useEffect(() => {
    if (!need) return;
    let current = true;
    const start = Date.now();
    api.hook(book!).then((h) => { if (current) setFound(h && Date.now() - start > LATE_MS ? { ...h, pop: false } : h); }, () => undefined); // without it Home is still whole
    return () => { current = false; };
  }, [need, book, after]);
  const hook = !wanted ? null : ready ?? (found && found.book_id === book && found.after_page === after ? found : null);
  useEffect(() => {
    if (!hook?.pop || !justArrived()) return;
    const key = `${hook.book_id} ${hook.after_page} ${hook.n}`;
    if (popped.has(key)) return;
    popped.add(key);
    settled();
    setAsking(true);
    void api.hookSeen(hook).catch(() => undefined);
  }, [hook]);
  return { hook, asking, close: () => setAsking(false) };
}

export const useReturn = (reload: () => void) => useEffect(() => onReturn(reload), [reload]);

/** The question, before anything else. One tap opens the page that answers it. */
export function Question({ hook, book, to, onClose }: { hook: Hook; book: NonNullable<Today["active_book"]>; to: string; onClose: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  const [guessing, setGuessing] = useState(false);
  const [guess, setGuess] = useState("");
  useEffect(() => { box.current?.showModal(); }, []);
  const open = () => {
    if (guess.trim()) void api.hookSeen(hook, guess.trim()).catch(() => undefined);
    onClose();
    go(to);
  };
  return (
    <dialog ref={box} className="question solid sun" aria-labelledby="question" onClose={onClose} onClick={(e) => { if (e.target === box.current) onClose(); }}>
      <form className="stack" onSubmit={(e) => { e.preventDefault(); open(); }}>
        <Cover title={book.title} author={book.author} slug={book.library_slug} />
        <p className="when">Before you read on in <cite>{book.title}</cite></p>
        <h2 id="question" className="wonder">{hook.question}</h2>
        {guessing && <label className="field"><span>Your guess</span><input autoFocus maxLength={300} value={guess} onChange={(e) => setGuess(e.target.value)} /></label>}
        <div className="row"><button className="primary big" autoFocus>{guessing && guess.trim() ? "Read on and see" : "Find out"}<Icon name="next" /></button>
          {!guessing && <button type="button" onClick={() => setGuessing(true)}>I have a guess</button>}
          <button type="button" className="quiet" style={{ margin: 0 }} onClick={onClose}>Not now</button></div>
      </form>
    </dialog>
  );
}

import { type ReactNode, useEffect, useRef, useState } from "react";
import type { Label } from "./lib/api";
import { messageOf } from "./lib/hooks";

const PATHS = {
  today: "M6 3h12v18l-6-4-6 4z",
  shelf: "M4 4h4v16H4zM8 6h4v14H8zM13.5 6.6l3.8-1 3.7 13.8-3.8 1z",
  review: "M4 12a8 8 0 0 1 14-5.3L20 9M20 4v5h-5M20 12a8 8 0 0 1-14 5.3L4 15M4 20v-5h5",
  vault: "M4 5h16v4H4zM5.5 9v11h13V9M10 13h4",
  settings: "M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4",
  mic: "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3",
  stop: "M7 7h10v10H7z",
  play: "M8 5l11 7-11 7z",
  pause: "M8 5v14M16 5v14",
  camera: "M4 8h4l1.5-2.5h5L16 8h4v11H4zM12 16a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  check: "M5 12.5l4.5 4.5L19 7.5",
  half: "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 4v16",
  differ: "M5 9h14M5 15h14M16 5L8 19",
  gap: "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16z",
  unsure: "M9 9a3 3 0 1 1 4.5 2.6c-1 .6-1.5 1.2-1.5 2.4M12 17.5v.1",
  close: "M6 6l12 12M18 6L6 18",
  alert: "M12 4l9 16H3zM12 10v4M12 17v.1",
} as const;

export const Icon = ({ name }: { name: keyof typeof PATHS }) => <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><path d={PATHS[name]} /></svg>;

export const VERDICTS: Record<Label, { text: string; icon: keyof typeof PATHS; look: string }> = {
  recalled: { text: "Kept", icon: "check", look: "kept" },
  recalled_after_cue: { text: "Kept, when asked", icon: "check", look: "kept" },
  partial: { text: "Partly", icon: "half", look: "kept partly" },
  contradicted: { text: "Page differs", icon: "differ", look: "mixed" },
  still_contradicted: { text: "Still differs", icon: "differ", look: "mixed" },
  absent: { text: "Didn't come up", icon: "gap", look: "none" },
  could_not_answer: { text: "Not yet", icon: "gap", look: "none" },
  unsure: { text: "Can't tell", icon: "unsure", look: "partly" },
};

export function Verdict({ label }: { label: Label }) {
  const v = VERDICTS[label];
  return <span className={`verdict ${v.look}`}><Icon name={v.icon} />{v.text}</span>;
}

export const Quote = ({ text, page }: { text: string; page: number | null }) => (
  <blockquote><mark>{text}</mark> {page !== null && <cite>p. {page}</cite>}</blockquote>
);

export const Failure = ({ message, retry }: { message?: string; retry?: () => void }) => message
  ? <div className="error" role="alert"><Icon name="alert" /><p>{message} {retry && <button type="button" className="quiet" style={{ minHeight: 0, padding: 0 }} onClick={retry}>Try again</button>}</p></div>
  : null;

export const Working = ({ children }: { children: ReactNode }) => <div className="working" role="status"><p>{children}</p></div>;

export const Field = ({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) => (
  <label className="field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>
);

export function Page({ title, aside, children }: { title: string; aside?: ReactNode; children: ReactNode }) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { document.title = `${title} · Cogni`; }, [title]);
  useEffect(() => heading.current?.focus({ preventScroll: true }), []); // tells a screen reader that the screen changed
  return (
    <div className={`page ${aside ? "with-margin" : ""}`}>
      <main className="main"><h1 ref={heading} tabIndex={-1}>{title}</h1>{children}</main>
      {aside && <aside className="margin" aria-label="Margin">{aside}</aside>}
    </div>
  );
}

/** Two taps instead of a dialog for things that can't be undone. */
export function Confirm({ label, sure, onConfirm, busy }: { label: string; sure: string; onConfirm: () => void; busy?: boolean }) {
  const [asked, setAsked] = useState(false);
  if (!asked) return <button type="button" className="quiet danger" onClick={() => setAsked(true)}>{label}</button>;
  return <span className="row"><button type="button" className="danger" disabled={busy} onClick={onConfirm}>{sure}</button><button type="button" className="quiet" onClick={() => setAsked(false)}>Keep it</button></span>;
}

/** Plays speech. The words are always on screen too, so nothing is lost when a browser blocks autoplay. */
export function Listen({ src, label, auto = false }: { src: string; label: string; auto?: boolean }) {
  const audio = useRef<HTMLAudioElement>(null);
  const [state, setState] = useState<"idle" | "loading" | "playing">("idle");
  const [error, setError] = useState<string>();
  const play = async (asked: boolean) => {
    setError(undefined);
    setState("loading");
    try {
      await audio.current!.play();
    } catch (e) {
      setState("idle");
      if (asked && !(e instanceof DOMException && e.name === "AbortError")) setError("The voice isn't available right now. The words are here to read.");
    }
  };
  useEffect(() => {
    if (auto) void play(false);
    return () => audio.current?.pause();
  }, [src, auto]);
  return (
    <span className="row">
      <audio ref={audio} src={src} preload="none" onPlaying={() => setState("playing")} onPause={() => setState("idle")} onEnded={() => setState("idle")} />
      <button type="button" onClick={() => (state === "playing" ? audio.current?.pause() : void play(true))} disabled={state === "loading"}>
        <Icon name={state === "playing" ? "pause" : "play"} />{state === "loading" ? "Getting the voice…" : state === "playing" ? "Pause" : label}
      </button>
      {error && <span className="pencil small" role="status">{error}</span>}
    </span>
  );
}

export const day = (iso: string) => new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" }).replaceAll(",", "");
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
export { messageOf };

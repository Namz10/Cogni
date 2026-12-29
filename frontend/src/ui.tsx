import { type ReactNode, useEffect, useRef, useState } from "react";
import type { Label } from "./lib/api";
import { messageOf } from "./lib/hooks";
import { type Theme, setTheme, useTheme } from "./lib/theme";

const PATHS = {
  today: "M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z",
  shelf: "M4 4h4v16H4zM8 6h4v14H8zM13.5 6.6l3.8-1 3.7 13.8-3.8 1z",
  memory: "M12 5a3 3 0 0 0-5.5 1.5A3.5 3.5 0 0 0 5 13a3.5 3.5 0 0 0 4 5 3 3 0 0 0 3-2zM12 5a3 3 0 0 1 5.5 1.5A3.5 3.5 0 0 1 19 13a3.5 3.5 0 0 1-4 5 3 3 0 0 1-3-2zM12 5v11",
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
  back: "M14 5l-7 7 7 7",
  next: "M10 5l7 7-7 7",
  plus: "M12 5v14M5 12h14",
  alert: "M12 4l9 16H3zM12 10v4M12 17v.1",
  sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6L19 19M5 19l1.4-1.4M17.6 6.4L19 5",
  moon: "M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",
  auto: "M12 4a8 8 0 1 0 0 16zM12 4a8 8 0 0 1 0 16",
  sound: "M4 10v4h4l5 4V6L8 10zM16.5 9a4 4 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11",
  silent: "M4 10v4h4l5 4V6L8 10zM17 10l4 4M21 10l-4 4",
  talk: "M4 5h16v11H11l-5 4v-4H4z",
  book: "M12 7c-2-1.5-5-2-8-1.5v12c3-.5 6 0 8 1.5 2-1.5 5-2 8-1.5v-12c-3-.5-6 0-8 1.5zM12 7v12",
  text: "M4 19l5-13 5 13M5.8 14.5h6.4M15 19l3-8 3 8M16 16.5h4",
} as const;
export type IconName = keyof typeof PATHS;

export const Icon = ({ name }: { name: IconName }) => <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><path d={PATHS[name]} /></svg>;

export const VERDICTS: Record<Label, { text: string; icon: IconName; look: string }> = {
  recalled: { text: "Remembered", icon: "check", look: "kept" },
  recalled_after_cue: { text: "Remembered when asked", icon: "check", look: "kept" },
  partial: { text: "Half of it", icon: "half", look: "kept" },
  contradicted: { text: "The book says otherwise", icon: "differ", look: "mixed" },
  still_contradicted: { text: "Still not what it says", icon: "differ", look: "mixed" },
  absent: { text: "Didn't come up", icon: "gap", look: "none" },
  could_not_answer: { text: "Not yet", icon: "gap", look: "none" },
  unsure: { text: "Can't tell", icon: "unsure", look: "none" },
};

export function Verdict({ label }: { label: Label }) {
  const v = VERDICTS[label];
  return <span className={`verdict ${v.look}`}><Icon name={v.icon} />{v.text}</span>;
}

export const Quote = ({ text, page }: { text: string; page: number | null }) => (
  <blockquote><mark>{text}</mark> {page !== null && <cite>p. {page}</cite>}</blockquote>
);

export const Failure = ({ message, retry }: { message?: string; retry?: () => void }) => message
  ? <div className="error" role="alert"><Icon name="alert" /><p>{message} {retry && <button type="button" className="quiet" onClick={retry}>Try again</button>}</p></div>
  : null;

/** Says so before a box is full. Without it, pasted words are cut off in silence. */
export const Room = ({ text, max }: { text: string; max: number }) => text.length > max * 0.9
  ? <small role="status">{text.length >= max ? `That's all that fits: ${max.toLocaleString("en-IN")} letters. Anything after that was left out.` : `Room for ${max - text.length} more letters.`}</small> : null;

/** Something is happening. */
export const Busy = () => <span className="busy" aria-hidden="true"><i /><i /><i /><i /></span>;
export const Working = ({ children }: { children: ReactNode }) => <div className="working" role="status"><Busy /><p>{children}</p></div>;

export const Badge = ({ icon }: { icon: IconName }) => <span className="badge"><Icon name={icon} /></span>;

/** The shape of a screen that is on its way. */
export const Bones = ({ label, heights }: { label: string; heights: string[] }) => (
  <div className="bones" role="status"><span className="sr">{label}</span>{heights.map((h, i) => <i key={i} style={{ height: h, animationDelay: `${i * 120}ms` }} />)}</div>
);

export const Meter = ({ of }: { of: number }) => <div className="meter" aria-hidden="true"><i style={{ width: `${Math.round(100 * Math.min(1, Math.max(0, of)))}%` }} /></div>;

export const Field = ({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) => (
  <label className="field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>
);

export function Page({ title, aside, children, before }: { title: string; aside?: ReactNode; children: ReactNode; before?: ReactNode }) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { document.title = `${title} · Cogni`; }, [title]);
  useEffect(() => heading.current?.focus({ preventScroll: true }), []); // tells a screen reader that the screen changed
  return (
    <div className={`page ${aside ? "with-margin" : ""}`}>
      <main className="main">{before}<h1 ref={heading} tabIndex={-1}>{title}</h1>{children}</main>
      {aside && <aside className="margin" aria-label="Your reading so far">{aside}</aside>}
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

const THEMES: [Theme, string, IconName][] = [["auto", "Auto", "auto"], ["light", "Light", "sun"], ["dark", "Dark", "moon"]];

export function ThemePicker() {
  const { theme } = useTheme();
  return (
    <fieldset className="field"><legend>Colours</legend>
      <div className="segments">{THEMES.map(([t, name, icon]) => <label key={t}><input type="radio" name="theme" checked={theme === t} onChange={() => setTheme(t)} /><Icon name={icon} />{name}</label>)}</div>
    </fieldset>
  );
}

export function ThemeSwitch() {
  const { shown } = useTheme();
  const other = shown === "dark" ? "light" : "dark";
  return <button type="button" className="round" aria-label={`Switch to ${other} colours`} title={`Switch to ${other} colours`} onClick={() => setTheme(other)}><Icon name={shown === "dark" ? "sun" : "moon"} /></button>;
}

export const day = (iso: string) => new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" }).replaceAll(",", "");
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
export const minutes = (words: number) => Math.max(1, Math.round(words / 220));
export { messageOf };

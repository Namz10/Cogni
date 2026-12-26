import { useRef, useState } from "react";
import { Axo } from "../axo";
import { type Status, api } from "../lib/api";
import { useAction } from "../lib/hooks";
import { ClipSender } from "../lib/uploads";
import { Failure, Icon, Working } from "../ui";
import { Pages } from "./Pages";
import { Wave, clock, useRecorder } from "./Recorder";

const MAX_CLIPS = 12;
const MAX_SECONDS = 235; // twelve clips even if every one is cut at the first pause

interface Props { id: string; from: number; to: number; isDemo: boolean; checked: boolean; status: Status; onStatus: (s: Status) => void }

export function Retell({ id, from, to, isDemo, checked, status, onStatus }: Props) {
  const [typing, setTyping] = useState(false);
  const [text, setText] = useState("");
  const { busy, error, run } = useAction();
  const sender = useRef<ClipSender | null>(null);

  const finish = () => run(async () => {
    const s = sender.current;
    if (!s?.count) return;
    if (await s.settle()) throw new Error("Part of your recording hasn't been sent yet. It's still here: check your connection.");
    onStatus(await api.retell(id, { chunks: Math.min(s.count, MAX_CLIPS) }));
  });
  const mic = useRecorder((clip) => sender.current?.add(clip), () => void finish(), MAX_SECONDS);

  const speak = () => {
    sender.current = new ClipSender((seq, clip) => api.sendAudio(id, seq, clip));
    void mic.start();
  };
  const sample = () => run(async () => {
    const clip = await (await fetch("/sample-retelling.mp3")).blob();
    await api.sendAudio(id, 0, clip);
    onStatus(await api.retell(id, { chunks: 1 }));
  });

  const on = mic.state === "recording";
  const checking = status.step === "reading_pages" || status.step === "finding_ideas";
  const unsent = Boolean(error && sender.current?.count);
  const level = on ? Math.min(1, Math.sqrt(mic.levels.at(-1) ?? 0) * 2.2) : 0;
  return (
    <>
      {status.step === "say_again" && <Failure message={status.progress_msg} />}
      <section className="field-card telling">
        {typing ? (
          <form className="stack wide" style={{ width: "100%", textAlign: "left" }} onSubmit={(e) => { e.preventDefault(); void run(async () => onStatus(await api.retell(id, { text }))); }}>
            <div style={{ justifySelf: "center" }}><Axo mood={busy ? "thinking" : "listening"} size={130} /></div>
            <label className="field"><span>Write it the way you'd tell a friend</span><textarea autoFocus required maxLength={6000} rows={6} value={text} onChange={(e) => setText(e.target.value)} /></label>
            <div className="row"><button className="primary big" disabled={busy || !text.trim()}>{busy ? "Sending…" : "That's what stayed"}</button>
              <button type="button" className="quiet" onClick={() => setTyping(false)}>Speak instead</button></div>
          </form>
        ) : <>
          <Axo mood={busy ? "thinking" : on ? "listening" : "curious"} size={200} level={level} />
          <p className="reading">{busy ? "Got it. Give me a second." : on ? "I'm listening. Pauses are fine." : "Tell me like I'm a friend who hasn't read it. Any language, or two at once."}</p>
          {on && <><p className="time" role="timer">{clock(mic.seconds)}</p><Wave levels={mic.levels} /></>}
          <button type="button" className="mic" aria-pressed={on} aria-label={on ? "Stop, I'm done" : "Start speaking"} disabled={busy || mic.state === "starting" || mic.state === "stopping"} onClick={on ? mic.stop : speak}>
            <Icon name={on ? "stop" : "mic"} />
          </button>
          <p className="small" role="status">{busy ? "Sending your words…" : on ? "Tap when you're done." : mic.state === "starting" ? "Starting the microphone…" : "Tap and talk. Half a minute is plenty."}</p>
          {!on && !busy && <button type="button" className="quiet" onClick={() => setTyping(true)}>Type instead</button>}
        </>}
        <Failure message={mic.error ?? error} retry={unsent ? finish : undefined} />
      </section>
      {!on && !busy && status.clips > 0 && !unsent && (
        <div className="row"><button type="button" onClick={() => run(async () => onStatus(await api.retell(id, { chunks: status.clips })))}>Use the recording I already made</button></div>
      )}

      {isDemo && !checked && !on && (
        <section className="card section">
          <h2>Can't talk right now?</h2>
          <p>Send a recorded retelling in Hindi and English. The voice is synthetic, and it gets one idea wrong on purpose. Everything after this tap runs live.</p>
          <div className="row"><button type="button" onClick={sample} disabled={busy}><Icon name="play" />Use the sample retelling</button><audio controls preload="none" src="/sample-retelling.mp3" aria-label="Sample retelling" /></div>
        </section>
      )}

      {!on && !isDemo && !checked && (
        <section className="card section">
          <h2>{status.ideas_count ? "Your pages are ready" : "Want it checked against the page?"}</h2>
          {checking ? <Working mood="reading">{status.progress_msg} You can start talking now.</Working> : status.step !== "say_again" && (status.ideas_count > 0 || status.step !== "idle") && <p>{status.progress_msg}</p>}
          {!checking && <>
            {!status.ideas_count && <p>Photograph one to three pages that mattered. Without them, Cogni keeps your words but can't check them.</p>}
            <Pages id={id} from={from} to={to} status={status} onStatus={onStatus} />
          </>}
        </section>
      )}
    </>
  );
}

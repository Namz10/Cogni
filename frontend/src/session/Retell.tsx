import { useCallback, useRef, useState } from "react";
import { type Status, api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import { ClipSender } from "../lib/uploads";
import { Failure, Icon, Working } from "../ui";
import { Pages } from "./Pages";
import { Wave, clock, useRecorder } from "./Recorder";

const MAX_CLIPS = 12;
const MAX_SECONDS = 235; // twelve clips even if every one is cut at the first pause

interface Props { id: string; from: number; to: number; isDemo: boolean; status: Status; onStatus: (s: Status) => void }

export function Retell({ id, from, to, isDemo, status, onStatus }: Props) {
  const [reading, setReading] = useState(isDemo && status.step !== "say_again" && !status.clips);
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
  if (reading) return <SamplePages from={from} onClose={() => { setReading(false); scrollTo(0, 0); }} />;
  return (
    <>
      <p className="reading">{typing ? "Close the book. Write what stayed, in any language you think in." : "Close the book and say what stayed, in any language you think in. Mixing them is fine."}</p>

      {status.step === "say_again" && <Failure message={status.progress_msg} />}
      {!on && !busy && status.clips > 0 && !unsent && (
        <div className="row"><button type="button" onClick={() => run(async () => onStatus(await api.retell(id, { chunks: status.clips })))}>Use the recording I already made</button></div>
      )}

      {typing ? (
        <form className="stack wide" onSubmit={(e) => { e.preventDefault(); void run(async () => onStatus(await api.retell(id, { text }))); }}>
          <label className="field"><span className="sr">What stayed with you</span><textarea autoFocus required maxLength={6000} rows={6} value={text} onChange={(e) => setText(e.target.value)} /></label>
          <div className="row"><button className="primary big" disabled={busy || !text.trim()}>{busy ? "Sending…" : "That's what stayed"}</button>
            <button type="button" className="quiet" onClick={() => setTyping(false)}>Speak instead</button></div>
        </form>
      ) : (
        <div className="recorder">
          <p className="time" role="timer">{clock(mic.seconds)}</p>
          <Wave levels={on ? mic.levels : []} />
          <button type="button" className="mic" aria-pressed={on} aria-label={on ? "Stop, I'm done" : "Start speaking"} disabled={busy || mic.state === "starting" || mic.state === "stopping"} onClick={on ? mic.stop : speak}>
            <Icon name={on ? "stop" : "mic"} />
          </button>
          <p className="pencil" role="status">{busy ? "Sending your words…" : on ? "Listening. Tap when you're done." : mic.state === "starting" ? "Starting the microphone…" : "Tap and speak, up to four minutes."}</p>
          {!on && <button type="button" className="quiet" onClick={() => setTyping(true)}>Type instead</button>}
        </div>
      )}
      <Failure message={mic.error ?? error} retry={unsent ? finish : undefined} />

      {isDemo && !on && (
        <section className="section">
          <h2>Don't want to speak?</h2>
          <p>Send a recorded retelling in Hindi and English. The voice is synthetic, and it gets one idea wrong on purpose. Everything after this tap runs live.</p>
          <div className="row"><button type="button" onClick={sample} disabled={busy}><Icon name="play" />Use the sample retelling</button><audio controls preload="none" src="/sample-retelling.mp3" aria-label="Sample retelling" /></div>
        </section>
      )}

      {!on && (
        <section className="section">
          <h2>{status.ideas_count ? "Your pages" : "Check it against the page"}</h2>
          {checking ? <Working>{status.progress_msg} You can start speaking now.</Working> : status.step !== "say_again" && (status.ideas_count > 0 || status.step !== "idle") && <p>{status.progress_msg}</p>}
          {!checking && !isDemo && <>
            {!status.ideas_count && <p>Photograph one to three pages that mattered. Without them Cogni keeps your words but can't check them.</p>}
            <Pages id={id} from={from} to={to} status={status} onStatus={onStatus} />
          </>}
        </section>
      )}
    </>
  );
}

/** Someone trying the sample hasn't read the book, so it opens first. */
function SamplePages({ from, onClose }: { from: number; onClose: () => void }) {
  const { data, error, reload } = useLoad(useCallback(async () => (await (await fetch("/sample-pages.txt")).text()).trim().split(/\n\s*\n/), []));
  return (
    <>
      <p>A minute of reading. Then the book closes, and you say what you remember.</p>
      <Failure message={error} retry={reload} />
      <article className="leaf book" lang="en">
        {data?.map((p, i) => <p key={i} data-page={i < 2 ? from + i : undefined}>{p}</p>)}
      </article>
      <div className="row"><button type="button" className="primary big" onClick={onClose}>Close the book</button><span className="pencil small">Translated by George Long, 1862. In the public domain.</span></div>
    </>
  );
}

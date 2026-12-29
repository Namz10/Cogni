import { useEffect, useRef, useState } from "react";
import { Tembo } from "../tembo";
import { type Status, api } from "../lib/api";
import { draftOf } from "../lib/drafts";
import { useAction } from "../lib/hooks";
import { ClipSender } from "../lib/uploads";
import { Busy, Failure, Icon, Room, Working } from "../ui";
import { Wave, clock, useRecorder } from "./Recorder";

const MAX_CLIPS = 12;
const MAX_SECONDS = 235; // twelve clips even if every one is cut at the first pause

interface Props { id: string; sample: boolean; status: Status; onStatus: (s: Status) => void; onAddPages?: () => void }

/** Dictation, and nothing else. */
export function Retell({ id, sample, status, onStatus, onAddPages }: Props) {
  const draft = draftOf(id); // leaving is safe: typed words are still here afterwards
  const [text, setText] = useState(draft.read);
  const [typing, setTyping] = useState(Boolean(text));
  useEffect(() => draft.keep(text), [draft, text]);
  const { busy, error, run } = useAction();
  const sender = useRef<ClipSender | null>(null);

  const finish = () => run(async () => {
    const s = sender.current;
    if (!s?.count) return;
    if (await s.settle()) throw new Error("Part of your recording hasn't been sent yet. It's still here: check your connection.");
    onStatus(await api.retell(id, { chunks: Math.min(s.count, MAX_CLIPS) }));
  });
  const mic = useRecorder((clip) => sender.current?.add(clip), () => void finish(), MAX_SECONDS);

  const send = () => run(async () => { const next = await api.retell(id, { text }); draft.keep(""); onStatus(next); });

  const speak = () => {
    sender.current = new ClipSender((seq, clip) => api.sendAudio(id, seq, clip));
    void mic.start();
  };
  const play = () => run(async () => {
    const clip = await (await fetch("/sample-retelling.mp3")).blob();
    await api.sendAudio(id, 0, clip);
    onStatus(await api.retell(id, { chunks: 1 }));
  });

  const on = mic.state === "recording";
  const unsent = Boolean(error && sender.current?.count);
  return (
    <>
      {status.step === "say_again" && <Failure message={status.progress_msg} />}
      <section className="field-card telling">
        {typing ? (
          <form className="stack wide" style={{ width: "100%", textAlign: "left" }} onSubmit={(e) => { e.preventDefault(); void send(); }}>
            <label className="field"><span>What do you remember from these pages?</span><textarea autoFocus required maxLength={6000} rows={6} value={text} onChange={(e) => setText(e.target.value)} /><Room text={text} max={6000} /></label>
            <div className="row"><button className="primary big" disabled={busy || !text.trim()}>{busy ? "Sending…" : "Check it"}</button>
              <button type="button" className="quiet" onClick={() => setTyping(false)}>Speak instead</button></div>
          </form>
        ) : <>
          <Tembo mind={busy ? "thinking" : on ? "listening" : "hello"} size={130} />
          <p className="reading">{on ? "Pauses are fine. Say it in any order." : "Say it from memory, in any order. Any language, or two at once."}</p>
          <p className="time" role="timer">{clock(on || busy ? mic.seconds : 0)}</p>
          {busy ? <Busy /> : <Wave levels={on ? mic.levels : []} />}
          <button type="button" className="mic" aria-pressed={on} aria-label={on ? "Stop, I'm done" : "Start speaking"} disabled={busy || mic.state === "starting" || mic.state === "stopping"} onClick={on ? mic.stop : speak}>
            <Icon name={on ? "stop" : "mic"} />
          </button>
          <p className="small" role="status">{busy ? "Sending your words…" : on ? "Tap when you're done." : mic.state === "starting" ? "Starting the microphone…" : "Tap and talk. Up to four minutes."}</p>
          {!on && !busy && <button type="button" className="quiet" onClick={() => setTyping(true)}>Type instead</button>}
        </>}
        <Failure message={mic.error ?? error} retry={unsent ? finish : undefined} />
      </section>
      {!on && !busy && status.clips > 0 && !unsent && (
        <div className="row"><button type="button" onClick={() => run(async () => onStatus(await api.retell(id, { chunks: status.clips })))}>Use the recording I already made</button></div>
      )}

      {onAddPages && !on && !busy && <PagesNote status={status} onAdd={onAddPages} />}

      {sample && !on && (
        <section className="card section">
          <h2>Can't talk right now?</h2>
          <p>Send a recorded retelling in Hindi and English. The voice is synthetic, and it gets one idea wrong on purpose. Everything after this tap runs live.</p>
          <div className="row"><button type="button" onClick={play} disabled={busy}><Icon name="play" />Use the sample retelling</button><audio controls preload="none" src="/sample-retelling.mp3" aria-label="Sample retelling" /></div>
        </section>
      )}
    </>
  );
}

/** One line about the pages, which are read while the reader talks. */
function PagesNote({ status, onAdd }: { status: Status; onAdd: () => void }) {
  const add = (label: string) => <button type="button" className="quiet" onClick={onAdd}>{label}</button>;
  if (status.step === "reading_pages" || status.step === "finding_ideas") return <Working>{status.progress_msg} You can start talking now.</Working>;
  if (status.retake_request || status.step === "no_source") return <p role="status">{status.progress_msg} {add("Try those pages again")}</p>;
  if (status.ideas_count) return <p className="pencil" role="status">{status.progress_msg}</p>;
  return status.step === "say_again" ? null : <p className="pencil">No pages yet, so there is nothing to check your words against. {add("Add pages")}</p>;
}

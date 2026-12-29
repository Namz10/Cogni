import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { messageOf } from "../lib/hooks";
import { type Recording, micError, record } from "../lib/audio";
import { Failure, Icon } from "../ui";

const BARS = 28;

/** The microphone's state. `onDone` runs once, after the last clip, however the recording ended. */
export function useRecorder(onClip: (clip: Blob) => void, onDone: () => void, maxSeconds: number, whole = false) {
  const [state, setState] = useState<"idle" | "starting" | "recording" | "stopping">("idle");
  const [seconds, setSeconds] = useState(0);
  const [levels, setLevels] = useState<number[]>([]);
  const [error, setError] = useState<string>();
  const live = useRef<Recording | null>(null);
  const gone = useRef(false);
  const handlers = useRef({ onClip, onDone });
  handlers.current = { onClip, onDone };

  const stop = useCallback(async () => {
    const recording = live.current;
    if (!recording) return;
    live.current = null;
    setState("stopping");
    await recording.stop();
    setState("idle");
    handlers.current.onDone();
  }, []);

  const start = async () => {
    setError(undefined);
    setState("starting");
    setSeconds(0);
    setLevels([]);
    try {
      const recording = await record({
        onClip: (clip) => { if (!gone.current) handlers.current.onClip(clip); },
        onLevel: (level) => setLevels((l) => [...l.slice(1 - BARS), level]),
        onInterrupted: () => void stop(),
      }, whole);
      if (gone.current) return void recording.stop(); // they left while the browser was still asking
      live.current = recording;
      setState("recording");
    } catch (e) {
      setState("idle");
      setError(micError(e));
    }
  };

  useEffect(() => {
    if (state !== "recording") return;
    const began = Date.now();
    const timer = setInterval(() => {
      const passed = Math.floor((Date.now() - began) / 1000);
      setSeconds(passed);
      if (passed >= maxSeconds) void stop();
    }, 250);
    return () => clearInterval(timer);
  }, [state, maxSeconds, stop]);

  useEffect(() => {
    gone.current = false;
    return () => { gone.current = true; void live.current?.stop(); live.current = null; };
  }, []);
  return { state, seconds, levels, error, start, stop };
}

export const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

export const Wave = ({ levels }: { levels: number[] }) => (
  <div className="wave" aria-hidden="true">
    {Array.from({ length: BARS }, (_, i) => <i key={i} style={{ height: `${Math.min(100, 8 + Math.sqrt(levels[levels.length - BARS + i] ?? 0) * 190)}%` }} />)}
  </div>
);

/** Speak instead of typing, for short answers. The words land in the text box, where they can be corrected before sending. */
export function Dictate({ listen = api.listen, onText, disabled }: { listen?: (clip: Blob) => Promise<{ text: string }>; onText: (text: string) => void; disabled?: boolean }) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<string>();
  const clip = useRef<Blob | null>(null);
  const mic = useRecorder((c) => { clip.current ??= c; }, async () => {
    if (!clip.current) return;
    setListening(true);
    try {
      onText((await listen(clip.current)).text);
    } catch (e) {
      setError(messageOf(e));
    }
    clip.current = null;
    setListening(false);
  }, 27, true);
  const on = mic.state === "recording";
  return (
    <span className="row">
      <button type="button" aria-pressed={on} disabled={disabled || listening || mic.state === "starting" || mic.state === "stopping"}
        onClick={() => { setError(undefined); void (on ? mic.stop() : mic.start()); }}>
        <Icon name={on ? "stop" : "mic"} />{listening ? "Writing it down…" : on ? <span className="num">Stop {clock(mic.seconds)}</span> : "Speak"}
      </button>
      <Failure message={mic.error ?? error} />
    </span>
  );
}

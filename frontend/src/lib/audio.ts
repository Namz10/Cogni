// Records speech as clips of under 30 seconds, the most Saaras takes at once, cutting where the reader pauses.

export const RATE = 16_000;
const SOFT_CUT = 20 * RATE; // from here on, cut at the first pause
const HARD_CUT = 28 * RATE; // or here, mid-word if need be
const FALLBACK_CLIP_MS = 27_000;

export function loudness(block: Int16Array): number {
  let sum = 0;
  for (const s of block) sum += s * s;
  return block.length ? Math.sqrt(sum / block.length) / 32768 : 0;
}

/** Collects 16 kHz samples and hands back a clip each time one is ready. */
export class Cutter {
  /** `whole`: never cut at a pause, for a short answer that must stay in one piece. */
  constructor(private whole = false) {}
  private blocks: Int16Array[] = [];
  private samples = 0;
  private energy = 0;

  push(block: Int16Array): Int16Array[] | null {
    const level = loudness(block);
    const quiet = this.blocks.length > 0 && level < 0.3 * (this.energy / this.blocks.length);
    this.blocks.push(block);
    this.samples += block.length;
    this.energy += level;
    return this.samples >= HARD_CUT || (!this.whole && this.samples >= SOFT_CUT && quiet) ? this.flush() : null;
  }

  flush(): Int16Array[] | null {
    const clip = this.blocks;
    this.blocks = [];
    this.samples = this.energy = 0;
    return clip.length ? clip : null;
  }
}

export function wav(blocks: Int16Array[]): Blob {
  const bytes = 2 * blocks.reduce((n, b) => n + b.length, 0);
  const head = new DataView(new ArrayBuffer(44));
  const text = (at: number, s: string) => [...s].forEach((c, i) => head.setUint8(at + i, c.charCodeAt(0)));
  text(0, "RIFF"); head.setUint32(4, 36 + bytes, true); text(8, "WAVEfmt "); head.setUint32(16, 16, true);
  head.setUint16(20, 1, true); head.setUint16(22, 1, true); head.setUint32(24, RATE, true); head.setUint32(28, 2 * RATE, true);
  head.setUint16(32, 2, true); head.setUint16(34, 16, true); text(36, "data"); head.setUint32(40, bytes, true);
  return new Blob([head, ...(blocks as Int16Array<ArrayBuffer>[])], { type: "audio/wav" });
}

export interface Recording { stop(): Promise<void> }
interface Handlers { onClip(clip: Blob): void; onLevel(level: number): void; onInterrupted(): void }

export function micError(e: unknown): string {
  const name = e instanceof DOMException ? e.name : "";
  if (name === "NotAllowedError") return "The microphone is blocked. Allow it in your browser's site settings, or type instead.";
  if (name === "NotFoundError") return "I can't find a microphone. You can type instead.";
  return "The microphone didn't start. Try again, or type instead.";
}

/** Must be called from a tap: browsers only start audio then. */
export async function record({ onClip, onLevel, onInterrupted }: Handlers, whole = false): Promise<Recording> {
  const context = new AudioContext(); // before the first await, while the tap still counts
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
  } catch (e) {
    await context.close();
    throw e;
  }
  const lock = await navigator.wakeLock?.request("screen").catch(() => null);
  let stopTaking: () => Promise<void>;
  try {
    stopTaking = await withWorklet(context, stream, onClip, onLevel, whole);
  } catch {
    stopTaking = withMediaRecorder(stream, onClip); // no level meter, but the same words
  }
  stream.getAudioTracks()[0]?.addEventListener("ended", onInterrupted); // a phone call, or the app went to the background
  return {
    async stop() {
      await stopTaking();
      stream.getTracks().forEach((t) => t.stop());
      await Promise.allSettled([context.close(), lock?.release()]);
    },
  };
}

async function withWorklet(context: AudioContext, stream: MediaStream, onClip: Handlers["onClip"], onLevel: Handlers["onLevel"], whole: boolean) {
  await context.resume();
  await context.audioWorklet.addModule("/recorder-worklet.js");
  const source = context.createMediaStreamSource(stream);
  const node = new AudioWorkletNode(context, "recorder", { numberOfOutputs: 0 });
  const cutter = new Cutter(whole);
  let flushed = () => {};
  node.port.onmessage = ({ data }: MessageEvent<Int16Array | "flushed">) => {
    if (data === "flushed") return flushed();
    onLevel(loudness(data));
    const clip = cutter.push(data);
    if (clip) onClip(wav(clip));
  };
  source.connect(node);
  return async () => {
    source.disconnect();
    await new Promise<void>((done) => {
      flushed = done;
      node.port.postMessage("flush");
      setTimeout(done, 500); // an interrupted context may never answer
    });
    const last = cutter.flush();
    if (last) onClip(wav(last));
  };
}

function withMediaRecorder(stream: MediaStream, onClip: Handlers["onClip"]) {
  const mimeType = ["audio/webm;codecs=opus", "audio/mp4"].find((t) => MediaRecorder.isTypeSupported(t));
  let stopped: Promise<void>;
  let recorder: MediaRecorder;
  const start = () => {
    recorder = new MediaRecorder(stream, { mimeType });
    stopped = new Promise((done) => {
      recorder.ondataavailable = (e) => { if (e.data.size) onClip(e.data); };
      recorder.onstop = () => done();
    });
    recorder.start();
  };
  start();
  // A piece of a longer file can't be played alone, so each clip is its own recording.
  const timer = setInterval(() => { recorder.stop(); start(); }, FALLBACK_CLIP_MS);
  return async () => {
    clearInterval(timer);
    if (recorder.state !== "inactive") recorder.stop();
    await stopped;
  };
}

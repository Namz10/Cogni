// The microphone and the voice of a conversation, on one audio context: a phone lets that start only from a tap, and only once.

/** Raw 16-bit samples as they arrive. A piece can end in the middle of a sample. */
export class Samples {
  private odd: number | null = null;

  add(piece: Uint8Array): Float32Array<ArrayBuffer> {
    const bytes = this.odd === null ? piece : new Uint8Array([this.odd, ...piece]);
    this.odd = bytes.length % 2 ? bytes[bytes.length - 1]! : null;
    const view = new DataView(bytes.buffer, bytes.byteOffset);
    return Float32Array.from({ length: bytes.length >> 1 }, (_, i) => view.getInt16(2 * i, true) / 32768);
  }
}

export class Sound {
  private context = new AudioContext(); // make a Sound inside the tap, before anything is awaited
  private stream?: MediaStream;
  private lock?: WakeLockSentinel | null;
  private stopTalking = () => {};

  constructor() {
    void this.context.resume();
  }

  async listen(onBlock: (block: Int16Array) => void, onLost: () => void): Promise<void> {
    await this.context.resume();
    const [stream] = await Promise.all([
      navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } }),
      this.context.audioWorklet.addModule("/recorder-worklet.js"),
    ]);
    if (this.context.state === "closed") return stream.getTracks().forEach((t) => t.stop()); // left while the browser was asking
    this.stream = stream;
    const node = new AudioWorkletNode(this.context, "recorder", { numberOfOutputs: 0 });
    node.port.onmessage = ({ data }: MessageEvent<Int16Array>) => onBlock(data);
    this.context.createMediaStreamSource(stream).connect(node);
    stream.getAudioTracks()[0]?.addEventListener("ended", onLost); // a phone call, or another app took the microphone
    this.lock = await navigator.wakeLock?.request("screen").catch(() => null);
  }

  /** Plays while it downloads. Settles when the last word is out, or at once after `hush`. */
  async play(url: string): Promise<void> {
    const cancel = new AbortController();
    const playing = new Set<AudioBufferSourceNode>();
    let hushed = false;
    let next = 0;
    let silent = () => {};
    this.stopTalking = () => { hushed = true; cancel.abort(); playing.forEach((s) => s.stop()); silent(); };
    try {
      const r = await fetch(url, { signal: cancel.signal });
      if (!r.ok || !r.body) throw new Error("no voice");
      const rate = Number(r.headers.get("X-Sample-Rate"));
      const samples = new Samples();
      const reader = r.body.getReader();
      for (let piece = await reader.read(); !piece.done && !hushed; piece = await reader.read()) {
        const wave = samples.add(piece.value);
        if (!wave.length) continue;
        const buffer = this.context.createBuffer(1, wave.length, rate);
        buffer.copyToChannel(wave, 0);
        const source = this.context.createBufferSource();
        source.buffer = buffer;
        source.connect(this.context.destination);
        next = Math.max(next, this.context.currentTime + 0.06); // a breath of slack, so a late piece doesn't click
        source.start(next);
        next += buffer.duration;
        playing.add(source);
        source.onended = () => { playing.delete(source); if (!playing.size) silent(); };
      }
      while (playing.size && !hushed) await new Promise<void>((done) => { silent = done; });
    } catch (e) {
      if (!hushed) throw e;
    }
  }

  hush(): void {
    this.stopTalking();
  }

  async close(): Promise<void> {
    this.hush();
    this.stream?.getTracks().forEach((t) => t.stop());
    await Promise.allSettled([this.context.state === "closed" ? undefined : this.context.close(), this.lock?.release()]);
  }
}

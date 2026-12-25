// Averages the microphone down to 16 kHz mono and posts it as 16-bit samples, a tenth of a second at a time.
class Recorder extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Int16Array(1600);
    this.filled = this.position = this.sum = this.count = 0;
    this.port.onmessage = () => {
      this.send();
      this.port.postMessage("flushed");
    };
  }

  send() {
    if (!this.filled) return;
    const block = this.block.slice(0, this.filled);
    this.port.postMessage(block, [block.buffer]);
    this.filled = 0;
  }

  process([input]) {
    const step = sampleRate / 16000;
    for (const sample of input[0] ?? []) {
      this.sum += sample;
      this.count++;
      if (++this.position < step) continue;
      this.block[this.filled++] = Math.max(-1, Math.min(1, this.sum / this.count)) * 32767;
      this.position -= step;
      this.sum = this.count = 0;
      if (this.filled === this.block.length) this.send();
    }
    return true;
  }
}
registerProcessor("recorder", Recorder);

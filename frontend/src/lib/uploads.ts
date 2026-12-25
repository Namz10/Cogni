// Sends clips while the reader is still speaking, and remembers the ones that didn't get through.

export class ClipSender {
  private next = 0;
  private failed = new Map<number, Blob>();
  private sending = new Set<Promise<void>>();

  constructor(private send: (seq: number, clip: Blob) => Promise<void>, private waits: number[] = [800, 2500]) {}

  add(clip: Blob): void {
    this.start(this.next++, clip);
  }

  get count(): number {
    return this.next;
  }

  /** How many clips are still missing once everything has been tried again. */
  async settle(): Promise<number> {
    const again = [...this.failed];
    this.failed.clear();
    for (const [seq, clip] of again) this.start(seq, clip);
    while (this.sending.size) await Promise.all(this.sending);
    return this.failed.size;
  }

  private start(seq: number, clip: Blob): void {
    const job = this.attempt(seq, clip).finally(() => this.sending.delete(job));
    this.sending.add(job);
  }

  private async attempt(seq: number, clip: Blob): Promise<void> {
    for (const wait of [...this.waits, null]) {
      try {
        return await this.send(seq, clip);
      } catch {
        if (wait === null) break;
        await new Promise((r) => setTimeout(r, wait));
      }
    }
    this.failed.set(seq, clip);
  }
}

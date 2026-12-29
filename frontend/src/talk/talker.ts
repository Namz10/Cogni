import { ApiError, BASE, type TalkTurn, api } from "../lib/api";
import { loudness, micError, wav } from "../lib/audio";
import { messageOf } from "../lib/hooks";
import { Ears } from "./ears";
import { Sound } from "./sound";

const LONELY = 60_000; // nobody has spoken for this long, so the microphone closes
const LONGEST_TURN = 4000;
const MUTED = "cogni-muted";

export type Phase = "off" | "starting" | "listening" | "thinking" | "speaking";
export interface View {
  phase: Phase;
  turns: TalkTurn[];
  saying: string; // this turn's words, as they are written down
  talking: boolean; // the reader is mid-sentence
  level: number;
  muted: boolean;
  note?: string;
  error?: string;
  retry?: () => void;
}
interface Piece { clip: Blob; text?: string; error?: unknown; job: Promise<void> }

/** One conversation: it listens, notices when the reader has finished, answers aloud, and listens again. */
export class Talker {
  view: View;
  private sound?: Sound;
  private ears = new Ears();
  private pieces: Piece[] = [];
  private handsFree = false;
  private closed = false;
  private lonely?: ReturnType<typeof setTimeout>;

  constructor(private id: string, turns: TalkTurn[], private show: (view: View) => void) {
    this.view = { phase: "off", turns, saying: "", talking: false, level: 0, muted: localStorage.getItem(MUTED) === "1" };
    show(this.view);
    document.addEventListener("visibilitychange", this.away);
  }

  private set(change: Partial<View>): void {
    if (this.closed) return;
    this.view = { ...this.view, ...change };
    this.show(this.view);
  }

  /** Opens the microphone, from a tap. From here on nobody has to press anything. */
  begin = async (): Promise<void> => {
    if (!await this.openMic()) return;
    const last = this.view.turns.at(-1);
    if (last && last.reply === null) await this.say(last.said); // Axo still owes an answer
    else this.listen();
  };

  private async openMic(): Promise<boolean> {
    await this.sound?.close();
    const sound = this.sound = new Sound();
    this.set({ phase: "starting", error: undefined, note: undefined, retry: undefined });
    try {
      await sound.listen(this.onBlock, this.pause);
    } catch (e) {
      this.set({ phase: "off", error: micError(e) });
      return false;
    }
    if (this.closed || this.sound !== sound) return false;
    this.handsFree = true;
    return true;
  }

  private listen(): void {
    if (!this.handsFree) return this.set({ phase: "off", level: 0 });
    this.ears.reset();
    this.pieces = [];
    this.set({ phase: "listening", saying: "", talking: false });
    this.waitForWords();
  }

  private waitForWords(): void {
    clearTimeout(this.lonely);
    this.lonely = setTimeout(() => { this.pause(); this.set({ note: "I closed the microphone, as it went quiet. Tap when you want to carry on." }); }, LONELY);
  }

  private onBlock = (block: Int16Array): void => {
    if (this.view.phase !== "listening") return; // Axo's own voice is not a turn
    const { clip, over, talking } = this.ears.push(block);
    if (clip) this.write(clip);
    if (talking) this.waitForWords();
    this.set({ talking, level: loudness(block) });
    if (over) void this.finish();
  };

  /** Writes down one stretch of speech while the reader goes on, so there is little left to wait for at the end. */
  private write(blocks: Int16Array[]): void {
    const piece: Piece = { clip: wav(blocks), job: Promise.resolve() };
    piece.job = this.transcribe(piece);
    this.pieces.push(piece);
  }

  private async transcribe(piece: Piece): Promise<void> {
    for (const wait of [500, 1500, null]) {
      try {
        piece.text = (await api.hear(this.id, piece.clip)).text;
        if (this.pieces.includes(piece)) this.set({ saying: this.words() });
        return;
      } catch (e) {
        piece.error = e;
        if (wait === null || !(e instanceof ApiError && e.retryable)) return;
        await new Promise((r) => setTimeout(r, wait));
      }
    }
  }

  private words = () => this.pieces.map((p) => p.text).filter(Boolean).join(" ");

  /** The reader's turn is over: they went quiet, or said so. */
  finish = async (): Promise<void> => {
    if (this.view.phase !== "listening") return;
    clearTimeout(this.lonely);
    const rest = this.ears.take();
    if (rest) this.write(rest);
    if (!this.pieces.length) return this.listen();
    await this.send();
  };

  private async send(): Promise<void> {
    this.set({ phase: "thinking", talking: false, level: 0 });
    await Promise.all(this.pieces.map((p) => p.job));
    if (this.view.phase !== "thinking") return;
    const lost = this.pieces.filter((p) => p.text === undefined);
    if (lost.length) return this.fail(lost[0]!.error, () => { for (const p of lost) p.job = this.transcribe(p); return this.send(); });
    const text = this.words();
    if (text) await this.say(text);
    else this.listen(); // a cough, or the television
  }

  /** From the keyboard, also a tap, so Axo may answer aloud. */
  type = (text: string): Promise<void> => {
    this.pause();
    this.sound ??= new Sound();
    return this.say(text);
  };

  private async say(text: string): Promise<void> {
    const answered = this.view.turns.filter((t) => t.reply !== null);
    const owed = this.view.turns.find((t) => t.reply === null)?.said;
    const said = (owed && owed !== text ? `${owed} ${text}` : text).slice(0, LONGEST_TURN);
    const n = answered.length;
    this.set({ phase: "thinking", saying: "", error: undefined, note: undefined, retry: undefined, turns: [...answered, { n, said, reply: null }] });
    try {
      this.set({ turns: [...answered, await api.say(this.id, n, said)] });
    } catch (e) {
      return this.fail(e, () => this.say(said));
    }
    await this.speak(n);
  }

  private async speak(n: number): Promise<void> {
    if (this.closed) return;
    if (this.sound && !this.view.muted) {
      this.set({ phase: "speaking" });
      try {
        await this.sound.play(`${BASE}/talks/${this.id}/turns/${n}/audio`);
      } catch {
        if (n === this.view.turns.length - 1) this.set({ note: "Axo's voice didn't come through, so read this one." });
      }
    }
    if (n !== this.view.turns.length - 1) return; // they typed on while Axo was still talking
    if (this.view.phase === "speaking" || this.view.phase === "thinking") this.listen();
  }

  /** The microphone closes, and the words stay. Trying again is a tap, so it can open the microphone too. */
  private fail(e: unknown, again: () => Promise<void>): void {
    const wasHandsFree = this.handsFree;
    const kept = this.pieces;
    this.pause();
    const retry = async () => {
      if (!wasHandsFree) this.sound = new Sound();
      else if (!await this.openMic()) return;
      this.pieces = kept;
      await again();
    };
    this.set({ error: messageOf(e), retry: e instanceof ApiError && e.retryable ? () => void retry() : undefined });
  }

  interrupt = (): void => this.sound?.hush();

  mute = (): void => {
    const muted = !this.view.muted;
    localStorage.setItem(MUTED, muted ? "1" : "0");
    this.set({ muted });
    if (muted) this.interrupt();
  };

  pause = (): void => {
    clearTimeout(this.lonely);
    this.handsFree = false;
    this.pieces = [];
    void this.sound?.close();
    this.sound = undefined;
    this.set({ phase: "off", saying: "", talking: false, level: 0 });
  };

  private away = (): void => { if (document.hidden && this.view.phase !== "off") this.pause(); };

  close(): void {
    this.pause();
    this.closed = true;
    document.removeEventListener("visibilitychange", this.away);
  }
}

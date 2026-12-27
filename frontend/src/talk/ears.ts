import { loudness } from "../lib/audio";

// Works out, from sound alone, when someone is talking, when they pause, and when it's the other person's turn.
const PAUSE = 6; // blocks of a tenth of a second. What was said so far is written down now, while we wait
const OVER = 15; // and after this much quiet, the turn is over
const LONGEST = 280; // Saaras takes 30 seconds at once
const BEFORE = 4; // kept from before the first loud moment, so the first syllable isn't lost
const MEMORY = 50; // five seconds: long enough to contain a gap between words, so its quietest moment is the room

export interface Heard { clip?: Int16Array[]; over: boolean; talking: boolean }

export class Ears {
  private levels = [0.004];
  private before: Int16Array[] = [];
  private clip: Int16Array[] | null = null;
  private loud = 0;
  private quiet = 0;
  private begun = false; // something has been said this turn

  push(block: Int16Array): Heard {
    const level = loudness(block);
    this.levels = [...this.levels.slice(1 - MEMORY), level];
    const speech = level > Math.min(0.05, Math.max(0.01, 2.5 * Math.min(...this.levels)));
    if (!this.clip) {
      this.before = [...this.before.slice(1 - BEFORE), block];
      this.loud = speech ? this.loud + 1 : 0;
      this.quiet = speech ? 0 : this.quiet + 1;
      if (this.loud >= 2) { // one loud block is a click or a cup being put down
        this.clip = this.before;
        this.before = [];
        this.begun = true;
      } else if (this.begun && this.quiet >= OVER) {
        this.begun = false;
        return { over: true, talking: false };
      }
      return { over: false, talking: this.begun };
    }
    this.clip.push(block);
    this.quiet = speech ? 0 : this.quiet + 1;
    if (this.quiet < PAUSE && this.clip.length < LONGEST) return { over: false, talking: true };
    return { clip: this.take()!, over: false, talking: true };
  }

  /** What has been said since the last pause, when the speaker says they're done without waiting for the quiet. */
  take(): Int16Array[] | null {
    const clip = this.clip;
    this.clip = null;
    this.loud = 0;
    return clip;
  }

  /** A new turn. What the room sounds like is remembered. */
  reset(): void {
    this.take();
    this.before = [];
    this.quiet = 0;
    this.begun = false;
  }
}

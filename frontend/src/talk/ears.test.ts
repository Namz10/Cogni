import { expect, test } from "vitest";
import { Ears } from "./ears";
import { Samples } from "./sound";

const block = (level: number) => new Int16Array(1600).fill(level * 32768);
const LOUD = 0.12, QUIET = 0.002;
/** Plays levels, a tenth of a second each, and says at which moment each clip came out and the turn ended. */
function hear(ears: Ears, levels: number[]) {
  const out = { clips: [] as [at: number, blocks: number][], over: [] as number[] };
  levels.forEach((l, at) => { const h = ears.push(block(l)); if (h.clip) out.clips.push([at, h.clip.length]); if (h.over) out.over.push(at); });
  return out;
}
const s = (level: number, seconds: number) => Array<number>(Math.round(seconds * 10)).fill(level);

test("what was said is written down at the first short pause, and the turn ends after a second and a half of quiet", () => {
  const { clips, over } = hear(new Ears(), [...s(QUIET, 1), ...s(LOUD, 2), ...s(QUIET, 2)]);
  expect(clips).toEqual([[35, 28]]); // 0.6 s after the last word, with 0.2 s kept from before the first
  expect(over).toEqual([44]); // 1.5 s after the last word
});

test("a pause for breath doesn't hand the turn over", () => {
  const { clips, over } = hear(new Ears(), [...s(LOUD, 1), ...s(QUIET, 1), ...s(LOUD, 1), ...s(QUIET, 2)]);
  expect(clips).toHaveLength(2);
  expect(over).toEqual([44]);
});

test("silence and a single click are nobody's turn", () => {
  expect(hear(new Ears(), [...s(QUIET, 5), LOUD, ...s(QUIET, 5)])).toEqual({ clips: [], over: [] });
});

test("a noisy room doesn't keep the turn open for ever", () => {
  const fan = 0.02;
  const { over } = hear(new Ears(), [...s(fan, 8), ...s(LOUD, 2), ...s(fan, 2)]);
  expect(over.at(-1)).toBe(114);
});

test("someone who never pauses is still heard, in pieces Saaras can take", () => {
  const { clips } = hear(new Ears(), s(LOUD, 60).map((l, i) => (i % 5 ? l : 0.004)));
  expect(clips.every(([, n]) => n <= 280)).toBe(true);
  expect(clips.length).toBeGreaterThanOrEqual(2);
});

test("saying you're done hands over what is left, once", () => {
  const ears = new Ears();
  hear(ears, s(LOUD, 1));
  expect(ears.take()).toHaveLength(10);
  expect(ears.take()).toBeNull();
});

test("sound that arrives cut in the middle of a sample is put back together", () => {
  const whole = new Uint8Array(new Int16Array([0, 16384, -16384, 32767]).buffer);
  const samples = new Samples();
  const heard = [whole.slice(0, 3), whole.slice(3, 4), whole.slice(4, 7), whole.slice(7)].flatMap((p) => [...samples.add(p)]);
  expect(heard).toEqual([0, 0.5, -0.5, 32767 / 32768]);
});

import { afterEach, expect, test, vi } from "vitest";
import { ApiError, api, onSignedOut, toError } from "./api";
import { Cutter, RATE, wav } from "./audio";
import { ClipSender } from "./uploads";

const block = (level: number) => new Int16Array(RATE / 10).fill(level);
const seconds = (clip: Int16Array[]) => clip.reduce((n, b) => n + b.length, 0) / RATE;

function cuts(levels: number[]): number[] {
  const cutter = new Cutter();
  const clips = levels.map((l) => cutter.push(block(l))).filter((c) => c !== null);
  const rest = cutter.flush();
  return [...clips, ...(rest ? [rest] : [])].map(seconds);
}

test("speech without a pause is cut before the 30 second limit and loses nothing", () => {
  const clips = cuts(Array(700).fill(8000));
  expect(Math.max(...clips)).toBeLessThan(30);
  expect(clips.reduce((a, b) => a + b)).toBeCloseTo(70);
});

test("a pause after 20 seconds is where the cut goes, and an earlier one is ignored", () => {
  const levels = Array(240).fill(8000);
  levels[100] = levels[215] = 50;
  expect(cuts(levels)).toEqual([21.6, 2.4]);
});

test("a short spoken answer stays in one piece, pause or not", () => {
  const cutter = new Cutter(true), levels = Array(270).fill(8000);
  levels[215] = 50;
  expect(levels.map((l) => cutter.push(block(l))).filter(Boolean)).toEqual([]);
  expect(seconds(cutter.flush()!)).toBeCloseTo(27);
});

test("a WAV clip declares its own size and rate", async () => {
  const clip = wav([Int16Array.from([1, -2]), Int16Array.from([3])]);
  const view = new DataView(await clip.arrayBuffer());
  expect([clip.size, view.getUint32(4, true), view.getUint32(24, true), view.getUint32(40, true)]).toEqual([50, 42, RATE, 6]);
  expect([view.getInt16(44, true), view.getInt16(46, true), view.getInt16(48, true)]).toEqual([1, -2, 3]);
});

test("a clip that fails twice still arrives, once, under its own number", async () => {
  const arrived: number[] = [];
  let failures = 2;
  const sender = new ClipSender(async (seq) => { if (seq === 0 && failures-- > 0) throw new Error("offline"); arrived.push(seq); }, [0, 0]);
  sender.add(new Blob()); sender.add(new Blob());
  expect(await sender.settle()).toBe(0);
  expect([sender.count, arrived.sort()]).toEqual([2, [0, 1]]);
});

test("clips that never arrived are kept and sent again next time", async () => {
  let online = false;
  const sender = new ClipSender(async () => { if (!online) throw new Error("offline"); }, [0]);
  sender.add(new Blob());
  expect(await sender.settle()).toBe(1);
  online = true;
  expect(await sender.settle()).toBe(0);
});

test("server errors keep their own words; anything else becomes a plain sentence", () => {
  expect(toError(409, { error: { code: "not_due", message: "This one isn't due yet.", retryable: false } })).toMatchObject({ code: "not_due", message: "This one isn't due yet." });
  expect(toError(502, "<html>")).toMatchObject({ retryable: true, message: "Cogni didn't answer properly. Try again." });
  expect(toError(413, null)).toMatchObject({ code: "upload_too_large", retryable: false });
});

afterEach(() => vi.unstubAllGlobals());

test("writes carry the header the server insists on, and reads don't", async () => {
  const fetcher = vi.fn(async (_: string, _init: RequestInit) => new Response("{}"));
  vi.stubGlobal("fetch", fetcher);
  await api.logPages("b", 1, 2, "key-12345");
  await api.today();
  expect(fetcher.mock.calls.map(([, init]) => init.headers)).toEqual([
    { "X-Cogni-Request": "1", "Content-Type": "application/json", "Idempotency-Key": "key-12345" }, {}]);
});

test("a lost connection is retryable, and an ended sign-in tells the app", async () => {
  vi.stubGlobal("fetch", async () => { throw new TypeError("Failed to fetch"); });
  await expect(api.today()).rejects.toMatchObject({ code: "offline", retryable: true });
  const out = vi.fn();
  onSignedOut(out);
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ error: { code: "not_signed_in", message: "Sign in to continue.", retryable: false } }), { status: 401 }));
  await expect(api.today()).rejects.toBeInstanceOf(ApiError);
  expect(out).toHaveBeenCalledOnce();
});

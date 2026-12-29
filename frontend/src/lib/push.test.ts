import { afterEach, expect, test, vi } from "vitest";
import { api } from "./api";
import { mayCall, stopListening } from "./push";

/** A browser that already listens for the last person who used it, or for nobody. */
function browser(listening: boolean, permission = "granted") {
  const sub = { endpoint: "https://push.example/1", toJSON: () => ({ endpoint: "https://push.example/1", keys: { p256dh: "p", auth: "a" } }), unsubscribe: vi.fn(async () => { live = false; return true; }) };
  let live = listening;
  const pushManager = { getSubscription: async () => (live ? sub : null), subscribe: vi.fn(async () => { live = true; return sub; }) };
  const notification = { permission, requestPermission: vi.fn(async () => (notification.permission = "granted")) };
  vi.stubGlobal("navigator", { serviceWorker: { getRegistration: async () => ({ pushManager }), ready: Promise.resolve({ pushManager }) } });
  vi.stubGlobal("window", { PushManager: 1, Notification: notification });
  vi.stubGlobal("Notification", notification);
  vi.stubGlobal("localStorage", { getItem: () => null, setItem: () => undefined });
  return { sub, pushManager, notification, listening: () => live };
}
const add = () => vi.spyOn(api, "addDevice").mockResolvedValue(undefined);
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

test("whoever closes a book here is the one who gets called from then on", async () => {
  const b = browser(true), sent = add();
  await mayCall();
  expect(sent).toHaveBeenCalledWith({ endpoint: b.sub.endpoint, p256dh: "p", auth: "a" });
  expect(b.notification.requestPermission).not.toHaveBeenCalled();
});

test("a bad connection costs nobody a device that works, but a new one starts over", async () => {
  const old = browser(true);
  vi.spyOn(api, "addDevice").mockRejectedValue(new Error("offline"));
  const told = vi.spyOn(api, "forgetDevice").mockResolvedValue(undefined);
  await mayCall();
  expect(old.listening()).toBe(true);
  const fresh = browser(false);
  vi.spyOn(api, "pushKey").mockResolvedValue({ key: "AAAA" });
  await mayCall();
  expect([fresh.listening(), told.mock.calls.length]).toEqual([false, 1]);
});

test("when a login runs out the browser stops listening, without asking the server", async () => {
  const b = browser(true), told = vi.spyOn(api, "forgetDevice");
  await stopListening();
  expect([b.listening(), told.mock.calls.length]).toEqual([false, 0]);
  vi.stubGlobal("navigator", {});
  await expect(stopListening()).resolves.toBeUndefined();
});

import { api } from "./api";

const ASKED = "cogni-asked";
const able = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
const current = async () => (await (await navigator.serviceWorker.getRegistration())?.pushManager.getSubscription()) ?? null;
const bytes = (text: string) => Uint8Array.from(atob(text.replaceAll("-", "+").replaceAll("_", "/")), (c) => c.charCodeAt(0));

/** The call is meant as a surprise, so the app never mentions it. The browser asks its own question, once per device, when a book is closed; it has to come from a tap.
    Whatever goes wrong here is nobody's trouble but ours. */
export async function mayCall(): Promise<void> {
  if (!able() || Notification.permission === "denied") return;
  try {
    if (Notification.permission === "default") {
      if (localStorage.getItem(ASKED)) return;
      localStorage.setItem(ASKED, "1");
      if ((await Notification.requestPermission()) !== "granted") return;
    }
    if (await current()) return;
    const [{ key }, worker] = await Promise.all([api.pushKey(), navigator.serviceWorker.ready]);
    const { endpoint, keys } = (await worker.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(key) })).toJSON();
    await api.addDevice({ endpoint: endpoint!, p256dh: keys!.p256dh!, auth: keys!.auth! });
  } catch {
    await turnOff().catch(() => undefined); // so the next closed book tries again
  }
}

/** When signing out: the next person on this browser must not get these. */
export async function turnOff(): Promise<void> {
  const sub = able() ? await current() : null;
  if (!sub) return;
  await api.forgetDevice(sub.endpoint).catch(() => undefined);
  await sub.unsubscribe();
}

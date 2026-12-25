/** Clears what this device kept for reading offline, so the next person to sign in here sees none of it. */
export async function forget(): Promise<void> {
  if ("caches" in window) await caches.delete("cogni-vault").catch(() => false);
}

export function installWorker(): void {
  if (import.meta.env.PROD && "serviceWorker" in navigator) void navigator.serviceWorker.register("/sw.js").catch(() => undefined); // offline reading is a bonus
}

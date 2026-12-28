// Offline: the app shell, and the reader's memory as it was last seen. Everything else needs the server.
const SHELL = "cogni-shell-3";
const VAULT = "cogni-vault";

self.addEventListener("install", (e) => e.waitUntil(caches.open(SHELL).then((c) => c.add("/")).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(
  caches.keys().then((names) => Promise.all(names.filter((n) => n !== SHELL && n !== VAULT).map((n) => caches.delete(n)))).then(() => self.clients.claim())));

async function freshFirst(request, cache, key) {
  try {
    const response = await fetch(request);
    if (response.ok) (await caches.open(cache)).put(key, response.clone());
    return response;
  } catch (e) {
    const kept = await (await caches.open(cache)).match(key);
    if (kept) return kept;
    throw e;
  }
}

async function keptFirst(request) {
  const cache = await caches.open(SHELL);
  const kept = await cache.match(request);
  if (kept) return kept;
  const response = await fetch(request);
  if (response.ok) cache.put(request, response.clone());
  return response;
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (e.request.mode === "navigate" && !url.pathname.startsWith("/api/")) e.respondWith(freshFirst(e.request, SHELL, "/"));
  else if (url.pathname.startsWith("/assets/")) e.respondWith(keptFirst(e.request)); // the name changes whenever the content does
  else if (url.pathname === "/api/v1/vault") e.respondWith(freshFirst(e.request, VAULT, "/api/v1/vault"));
});

// A question from the book. Not while the app is on the screen: it asks there itself.
self.addEventListener("push", (e) => e.waitUntil((async () => {
  const m = e.data?.json() ?? {};
  const open = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
  if (open.some((c) => c.visibilityState === "visible")) return;
  await self.registration.showNotification(m.title ?? "Cogni", { body: m.body, icon: "/icon-192.png", tag: "cogni-question", renotify: true, data: m.url ?? "/" });
})()));

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = new URL(e.notification.data, location.origin).href;
  e.waitUntil((async () => {
    const [open] = await self.clients.matchAll({ type: "window" });
    if (!open) return self.clients.openWindow(url);
    await open.focus();
    return open.navigate(url);
  })());
});

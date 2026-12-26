import { type AnchorHTMLAttributes, type MouseEvent, useSyncExternalStore } from "react";
import { flushSync } from "react-dom";

const changed = new EventTarget();
const subscribe = (f: () => void) => {
  addEventListener("popstate", f);
  changed.addEventListener("go", f);
  return () => { removeEventListener("popstate", f); changed.removeEventListener("go", f); };
};

export const usePath = () => useSyncExternalStore(subscribe, () => location.pathname);

/** Runs a change of screen as one short cross-fade, where the browser can. */
export function smoothly(change: () => void): void {
  if (!document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches || document.hidden) return change();
  const t = document.startViewTransition(() => flushSync(change));
  t.ready.catch(() => undefined); // a second tap skips the first animation, which is not an error
  t.finished.catch(() => undefined);
}

export function go(path: string, { replace = false } = {}): void {
  if (path === location.pathname) return;
  smoothly(() => {
    history[replace ? "replaceState" : "pushState"](null, "", path);
    changed.dispatchEvent(new Event("go"));
    scrollTo({ top: 0, behavior: "instant" });
  });
}

export function Link({ to, ...rest }: { to: string } & AnchorHTMLAttributes<HTMLAnchorElement>) {
  const follow = (e: MouseEvent) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.button) return;
    e.preventDefault();
    go(to);
  };
  return <a href={to} onClick={follow} {...rest} />;
}

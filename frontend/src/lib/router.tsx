import { type AnchorHTMLAttributes, type MouseEvent, useSyncExternalStore } from "react";

const changed = new EventTarget();
const subscribe = (f: () => void) => {
  addEventListener("popstate", f);
  changed.addEventListener("go", f);
  return () => { removeEventListener("popstate", f); changed.removeEventListener("go", f); };
};

export const usePath = () => useSyncExternalStore(subscribe, () => location.pathname);

export function go(path: string): void {
  if (path === location.pathname) return;
  history.pushState(null, "", path);
  changed.dispatchEvent(new Event("go"));
  scrollTo(0, 0);
}

export function Link({ to, ...rest }: { to: string } & AnchorHTMLAttributes<HTMLAnchorElement>) {
  const follow = (e: MouseEvent) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.button) return;
    e.preventDefault();
    go(to);
  };
  return <a href={to} onClick={follow} {...rest} />;
}

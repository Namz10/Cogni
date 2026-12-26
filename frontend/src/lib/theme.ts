import { useSyncExternalStore } from "react";

export type Theme = "auto" | "light" | "dark";
const KEY = "cogni-theme";
const PAPER = { light: "#f5efe4", dark: "#191223" };
const dark = matchMedia("(prefers-color-scheme: dark)");
const listeners = new Set<() => void>();

const chosen = (): Theme => (document.documentElement.dataset.theme as Theme | undefined) ?? "auto";
export const shown = (): "light" | "dark" => { const t = chosen(); return t === "auto" ? (dark.matches ? "dark" : "light") : t; };

function changed() {
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", PAPER[shown()]); // the browser's own bar
  listeners.forEach((f) => f());
}

export function setTheme(theme: Theme): void {
  if (theme === "auto") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = theme;
  try { localStorage.setItem(KEY, theme); } catch { /* private window: it lasts until the tab closes */ }
  changed();
}

export function followTheme(): void {
  dark.addEventListener("change", changed);
  changed();
}

const subscribe = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };
export const useTheme = () => ({ theme: useSyncExternalStore(subscribe, chosen), shown: useSyncExternalStore(subscribe, shown) });

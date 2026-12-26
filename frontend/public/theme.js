// Runs before the first paint, so the page never flashes the wrong theme. A file, because the security policy forbids inline scripts.
try {
  const theme = localStorage.getItem("cogni-theme");
  if (theme === "light" || theme === "dark") document.documentElement.dataset.theme = theme;
} catch {}

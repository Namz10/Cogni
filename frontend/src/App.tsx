import { useEffect, useState } from "react";

type Status = "checking" | "ready" | "down";

const COPY: Record<Status, string> = {
  checking: "Checking the server…",
  ready: "The server and database are up.",
  down: "The server or its database isn't responding.",
};

// Day 1 shell: proves the frontend and API deploy together. Screens arrive in Phase 2.3.
export function App() {
  const [status, setStatus] = useState<Status>("checking");

  useEffect(() => {
    const abort = new AbortController();
    fetch("/api/v1/health", { signal: abort.signal })
      .then((r) => setStatus(r.ok ? "ready" : "down"))
      .catch(() => {
        if (!abort.signal.aborted) setStatus("down");
      });
    return () => abort.abort();
  }, []);

  return (
    <main>
      <h1>Cogni</h1>
      <p>Read it. Say it. Keep it.</p>
      <p role="status">{COPY[status]}</p>
    </main>
  );
}

import { useCallback, useEffect, useState } from "react";
import { Ask, AskWhich } from "./ask/Ask";
import { ApiError, type Me, api, onSignedOut } from "./lib/api";
import { settled, usePresence } from "./lib/arrival";
import { forgetDrafts } from "./lib/drafts";
import { forgetLoaded, messageOf } from "./lib/hooks";
import { forget } from "./lib/offline";
import { stopListening } from "./lib/push";
import { Link, go, usePath } from "./lib/router";
import { After } from "./screens/After";
import { CheckPages, CheckWhich } from "./screens/Check";
import { Companion } from "./screens/Companion";
import { Home } from "./screens/Home";
import { Landing } from "./screens/Landing";
import { Memory } from "./screens/Memory";
import { Reader } from "./screens/Reader";
import { Settings } from "./screens/Settings";
import { Shelf } from "./screens/Shelf";
import { Session } from "./session/Session";
import { Choose } from "./talk/Choose";
import { Talk } from "./talk/Talk";
import { Busy, Failure, Icon, Page } from "./ui";

const TABS = [["/", "Home", "today"], ["/shelf", "Books", "shelf"], ["/memory", "Memory", "memory"]] as const;
const MEMORY = /^\/(memory|review|vault)$/; // the last two are its old addresses

/** Nothing of one reader may be left for the next one on this device. */
const clean = () => { forgetLoaded(); forgetDrafts(); void forget(); };

export function App() {
  const [me, setMe] = useState<Me | null>(); // undefined while finding out
  const [error, setError] = useState<ApiError>();
  const load = useCallback(() => {
    setError(undefined);
    api.me().then(setMe, (e: unknown) => {
      if (e instanceof ApiError && e.status === 401) setMe(null);
      else setError(e instanceof ApiError ? e : new ApiError(0, "unknown", messageOf(e), true));
    });
  }, []);
  useEffect(() => { onSignedOut(() => { clean(); void stopListening().catch(() => undefined); setMe(null); }); load(); }, [load]);

  const signIn = (user: Me, to = "/") => { clean(); setMe(user); go(to); };
  const signOut = () => { clean(); setMe(null); go("/"); };
  if (me === null) return <Landing onSignIn={signIn} />;
  if (!me) return error?.code === "offline" && MEMORY.test(location.pathname) ? <Shell due={0}><Memory /></Shell>
    : <main className="join">{error ? <div className="card"><Failure message={error.message} retry={load} /></div> : <div className="waiting" role="status"><Busy /><span className="sr">Opening Cogni.</span></div>}</main>;
  return <SignedIn me={me} onMe={setMe} onSignOut={signOut} />;
}

function SignedIn({ me, onMe, onSignOut }: { me: Me; onMe: (me: Me) => void; onSignOut: () => void }) {
  const path = usePath();
  const [due, setDue] = useState(0);
  usePresence(true);
  useEffect(() => { if (path !== "/") settled(); }, [path]); // they came for something: no question in the way
  const session = /^\/session\/([\w-]+)$/.exec(path)?.[1];
  const sitting = /^\/read\/([\w-]+)\/(\d+)$/.exec(path);
  const after = /^\/after\/([\w-]+)$/.exec(path)?.[1];
  const pages = /^\/pages\/([\w-]+)$/.exec(path)?.[1];
  const own = /^\/with\/([\w-]+)$/.exec(path)?.[1];
  const checking = /^\/check(?:\/([\w-]+))?$/.exec(path);
  const asking = /^\/ask(?:\/([\w-]+))?$/.exec(path);
  const talking = /^\/talk(?:\/([\w-]+))?$/.exec(path);
  // While reading, asking, checking or talking, everything else steps out of the way.
  if (sitting) return <Reader key={path} slug={sitting[1]!} n={Number(sitting[2])} demo={me.is_demo} />;
  if (after) return <Shell focus due={due}><After key={after} id={after} /></Shell>;
  if (pages) return <Shell focus due={due}><CheckPages key={pages} id={pages} demo={me.is_demo} /></Shell>;
  if (own) return <Shell focus due={due}><Companion id={own} /></Shell>;
  if (checking) return <Shell focus world="tembo" due={due}>{checking[1] ? <CheckPages check id={checking[1]} demo={me.is_demo} /> : <CheckWhich me={me} />}</Shell>;
  if (asking) return <Shell focus world="lumen" due={due}>{asking[1] ? <Ask key={asking[1]} id={asking[1]} /> : <AskWhich me={me} />}</Shell>;
  if (talking) return <Shell focus world="axo" due={due}>{talking[1] ? <Talk key={talking[1]} id={talking[1]} /> : <Choose />}</Shell>;
  if (session) return <Shell focus world="tembo" due={due}><Session key={session} id={session} me={me} /></Shell>;
  return (
    <Shell due={due} world={MEMORY.test(path) ? "tembo" : undefined}>
      {path === "/" ? <Home me={me} onDue={setDue} />
        : path === "/shelf" ? <Shelf me={me} />
        : MEMORY.test(path) ? <Memory me={me} onDue={setDue} />
        : path === "/settings" ? <Settings me={me} onMe={onMe} onSignOut={onSignOut} />
        : <Page title="No such page"><p>That address doesn't lead anywhere. <Link to="/">Go to Home</Link>.</p></Page>}
    </Shell>
  );
}

/** Each character has a colour world of its own, so the screen says whose it is before a word is read. */
function Shell({ due, focus = false, world, children }: { due: number; focus?: boolean; world?: "lumen" | "tembo" | "axo"; children: React.ReactNode }) {
  const path = usePath();
  useEffect(() => { document.documentElement.dataset.world = world ?? ""; return () => { delete document.documentElement.dataset.world; }; }, [world]);
  if (focus) return <div className="app focus">{children}</div>;
  return (
    <div className="app">
      <nav className="nav" aria-label="Main">
        <Link to="/" className="brand" aria-label="Cogni, home"><img src="/logo-small.webp" alt="" width="40" height="40" />Cogni</Link>
        {TABS.map(([to, name, icon]) => (
          <Link key={to} to={to} aria-current={path === to || (to === "/memory" && MEMORY.test(path)) ? "page" : undefined}><Icon name={icon} /><span>{name}</span>
            {to === "/memory" && due > 0 && <span className="count" aria-label={`${due} due`}>{due}</span>}</Link>
        ))}
        <Link to="/settings" className="last" aria-current={path === "/settings" ? "page" : undefined}><Icon name="settings" /><span>Settings</span></Link>
      </nav>
      {children}
    </div>
  );
}

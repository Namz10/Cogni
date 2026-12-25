import { useCallback, useEffect, useState } from "react";
import { ApiError, type Me, api, onSignedOut } from "./lib/api";
import { messageOf } from "./lib/hooks";
import { forget } from "./lib/offline";
import { Link, go, usePath } from "./lib/router";
import { Landing } from "./screens/Landing";
import { Review } from "./screens/Review";
import { Settings } from "./screens/Settings";
import { Shelf } from "./screens/Shelf";
import { Today } from "./screens/Today";
import { Vault } from "./screens/Vault";
import { Session } from "./session/Session";
import { Failure, Icon, Page, Working } from "./ui";

const TABS = [["/", "Today", "today"], ["/shelf", "Shelf", "shelf"], ["/review", "Review", "review"], ["/vault", "Vault", "vault"]] as const;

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
  useEffect(() => { onSignedOut(() => setMe(null)); load(); }, [load]);

  const signIn = (user: Me) => { void forget(); setMe(user); go("/"); };
  const signOut = () => { void forget(); setMe(null); go("/"); };
  if (me === null) return <Landing onSignIn={signIn} />;
  if (!me) return error?.code === "offline" && location.pathname === "/vault" ? <Shell due={0}><Vault /></Shell> : <main className="landing">{error ? <Failure message={error.message} retry={load} /> : <Working>Opening Cogni.</Working>}</main>;
  return <SignedIn me={me} onMe={setMe} onSignOut={signOut} />;
}

function SignedIn({ me, onMe, onSignOut }: { me: Me; onMe: (me: Me) => void; onSignOut: () => void }) {
  const path = usePath();
  const [due, setDue] = useState(0);
  const session = /^\/session\/([\w-]+)$/.exec(path)?.[1];
  return (
    <Shell due={due}>
      {session ? <Session key={session} id={session} me={me} />
        : path === "/" ? <Today me={me} onDue={setDue} />
        : path === "/shelf" ? <Shelf me={me} />
        : path === "/review" ? <Review me={me} onDue={setDue} />
        : path === "/vault" ? <Vault />
        : path === "/settings" ? <Settings me={me} onMe={onMe} onSignOut={onSignOut} />
        : <Page title="No such page"><p>That address doesn't lead anywhere. <Link to="/">Go to Today</Link>.</p></Page>}
    </Shell>
  );
}

function Shell({ due, children }: { due: number; children: React.ReactNode }) {
  const path = usePath();
  return (
    <div className="app">
      <nav className="nav" aria-label="Main">
        <Link to="/" className="brand">Cogni</Link>
        {TABS.map(([to, name, icon]) => (
          <Link key={to} to={to} aria-current={path === to ? "page" : undefined}><Icon name={icon} /><span>{name}</span>
            {to === "/review" && due > 0 && <span className="count" aria-label={`${due} due`}>{due}</span>}</Link>
        ))}
        <Link to="/settings" className="last" aria-current={path === "/settings" ? "page" : undefined}><Icon name="settings" /><span>Settings</span></Link>
      </nav>
      {children}
    </div>
  );
}

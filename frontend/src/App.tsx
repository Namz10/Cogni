import { useCallback, useEffect, useState } from "react";
import { Ask, AskWhich } from "./ask/Ask";
import { ApiError, type Me, api, onSignedOut } from "./lib/api";
import { forgetLoaded, messageOf } from "./lib/hooks";
import { forget } from "./lib/offline";
import { Link, go, usePath } from "./lib/router";
import { CheckPages, CheckWhich } from "./screens/Check";
import { Companion } from "./screens/Companion";
import { Home } from "./screens/Home";
import { Landing } from "./screens/Landing";
import { Reader } from "./screens/Reader";
import { Review } from "./screens/Review";
import { Settings } from "./screens/Settings";
import { Shelf } from "./screens/Shelf";
import { Vault } from "./screens/Vault";
import { Session } from "./session/Session";
import { Choose } from "./talk/Choose";
import { Talk } from "./talk/Talk";
import { Busy, Failure, Icon, Page } from "./ui";

const TABS = [["/", "Home", "today"], ["/shelf", "Books", "shelf"], ["/review", "Review", "review"], ["/vault", "Kept", "vault"]] as const;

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

  const clean = () => { forgetLoaded(); void forget(); };
  const signIn = (user: Me, to = "/") => { clean(); setMe(user); go(to); };
  const signOut = () => { clean(); setMe(null); go("/"); };
  if (me === null) return <Landing onSignIn={signIn} />;
  if (!me) return error?.code === "offline" && location.pathname === "/vault" ? <Shell due={0}><Vault /></Shell>
    : <main className="join">{error ? <div className="card"><Failure message={error.message} retry={load} /></div> : <div className="waiting" role="status"><Busy /><span className="sr">Opening Cogni.</span></div>}</main>;
  return <SignedIn me={me} onMe={setMe} onSignOut={signOut} />;
}

function SignedIn({ me, onMe, onSignOut }: { me: Me; onMe: (me: Me) => void; onSignOut: () => void }) {
  const path = usePath();
  const [due, setDue] = useState(0);
  const session = /^\/session\/([\w-]+)$/.exec(path)?.[1];
  const sitting = /^\/read\/([\w-]+)\/(\d+)$/.exec(path);
  const own = /^\/with\/([\w-]+)$/.exec(path)?.[1];
  const checking = /^\/check(?:\/([\w-]+))?$/.exec(path);
  const asking = /^\/ask(?:\/([\w-]+))?$/.exec(path);
  const talking = /^\/talk(?:\/([\w-]+))?$/.exec(path);
  // While reading, asking, checking or talking, everything else steps out of the way.
  if (sitting) return <Reader key={path} slug={sitting[1]!} n={Number(sitting[2])} />;
  if (own) return <Shell focus due={due}><Companion id={own} /></Shell>;
  if (checking) return <Shell focus due={due}>{checking[1] ? <CheckPages id={checking[1]} /> : <CheckWhich me={me} />}</Shell>;
  if (asking) return <Shell focus due={due}>{asking[1] ? <Ask key={asking[1]} id={asking[1]} /> : <AskWhich me={me} />}</Shell>;
  if (talking) return <Shell focus due={due}>{talking[1] ? <Talk key={talking[1]} id={talking[1]} /> : <Choose />}</Shell>;
  if (session) return <Shell focus due={due}><Session key={session} id={session} me={me} /></Shell>;
  return (
    <Shell due={due}>
      {path === "/" ? <Home me={me} onDue={setDue} />
        : path === "/shelf" ? <Shelf me={me} />
        : path === "/review" ? <Review me={me} onDue={setDue} />
        : path === "/vault" ? <Vault />
        : path === "/settings" ? <Settings me={me} onMe={onMe} onSignOut={onSignOut} />
        : <Page title="No such page"><p>That address doesn't lead anywhere. <Link to="/">Go to Home</Link>.</p></Page>}
    </Shell>
  );
}

function Shell({ due, focus = false, children }: { due: number; focus?: boolean; children: React.ReactNode }) {
  const path = usePath();
  if (focus) return <div className="app focus">{children}</div>;
  return (
    <div className="app">
      <nav className="nav" aria-label="Main">
        <Link to="/" className="brand" aria-label="Cogni, home"><img src="/logo-small.webp" alt="" width="40" height="40" />Cogni</Link>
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

import { useEffect, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import AppBar from "@mui/material/AppBar";
import Button from "@mui/material/Button";
import { NewsFeed } from "./NewsFeed";
import { ArticlePage } from "./ArticlePage";
import { TrendsPage } from "./TrendsPage";
import { BookmarksPage } from "./BookmarkPages";
import { TechnologiesPage } from "./TechnologiesPage";
import { DiscoverPage } from "./DiscoverPage";
import { WelcomePage } from "./WelcomePage";
import accountWorkspace from "./assets/readx-workspace.webp";
import accountReading from "./assets/readx-reading.webp";
import "./index.css";
import "./account.css";
import "./discovery.css";
import "./editorial.css";

type Account = { id: number; email: string };
type Mode = "login" | "register";

async function authRequest(path: string, init?: RequestInit) {
  return fetch(`/api/auth/${path}`, init);
}

async function errorMessage(response: Response): Promise<string> {
  const body = await response.json().catch(() => null);
  if (typeof body?.detail === "string") return body.detail;
  if (response.status === 422) return "Enter a valid email and an 8–128 character password.";
  return "ReadX could not complete the request. Try again.";
}

function AccountPage() {
  const [mode, setMode] = useState<Mode>("login");
  const [account, setAccount] = useState<Account | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    authRequest("me")
      .then(async (response) => {
        if (response.ok) setAccount(await response.json());
        else if (response.status !== 401) setError(await errorMessage(response));
      })
      .catch(() => setError("Could not connect to ReadX."))
      .finally(() => setLoading(false));
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = await authRequest(mode, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(data)),
      });
      if (!response.ok) throw new Error(await errorMessage(response));
      if (mode === "register") {
        setMode("login");
        setNotice("Account created. Sign in to continue.");
      } else {
        const next = new URLSearchParams(window.location.search).get("next");
        if (next && /^\/(?:news|bookmarks|articles\/\d+)?$/.test(next)) {
          window.location.assign(next);
          return;
        }
        window.location.assign("/");
      }
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not connect to ReadX.");
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    setBusy(true);
    setError("");
    try {
      const response = await authRequest("logout", { method: "POST" });
      if (!response.ok) throw new Error(await errorMessage(response));
      window.location.assign("/");
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not sign out.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main id="main-content" className="account-page">
      <aside className="account-side">
        <div className="account-images" aria-hidden="true">
          <img src={accountWorkspace} alt="" width={1280} height={720} />
          <img src={accountReading} alt="" width={720} height={480} />
        </div>
        <p>Follow your technologies. Save the stories worth revisiting.</p>
      </aside>
      <div className="account-panel">
        <h1>{loading ? "Account" : account ? "Your account" : mode === "login" ? "Sign in" : "Create an account"}</h1>
        {error && <p role="alert">{error}</p>}
        {notice && !account && <p role="status">{notice}</p>}
        {loading ? <p role="status">Checking session…</p> : account ? (
          <section className="space-y-3">
            <p>Signed in as {account.email}</p>
            <button className="account-submit" disabled={busy} onClick={signOut}>Sign out</button>
          </section>
        ) : (
          <>
            <form key={mode} className="account-form" onSubmit={submit}>
              <label>Email
                <input name="email" type="email" autoComplete="email" maxLength={254} required />
              </label>
              <label>Password
                <input name="password" type="password" autoComplete={mode === "register" ? "new-password" : "current-password"} minLength={8} maxLength={128} required />
              </label>
              <button className="account-submit" disabled={busy} type="submit">
                {mode === "login" ? "Sign in" : "Register"}
              </button>
            </form>
            <button className="underline" type="button" disabled={busy} onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
              setNotice("");
            }}>
              {mode === "login" ? "Create an account" : "Back to sign in"}
            </button>
          </>
        )}
      </div>

    </main>
  );
}

function NewsHome() {
  const [signedIn, setSignedIn] = useState(false);
  useEffect(() => {
    const request = new AbortController();
    authRequest("me", { signal: request.signal })
      .then((response) => setSignedIn(response.ok))
      .catch(() => {});
    return () => request.abort();
  }, []);
  return <main id="main-content" className="feed-page">
    <NewsFeed signedIn={signedIn} />
  </main>;
}

const requestedPath = window.location.pathname.replace(/\/$/, "") || "/";
const searchParams = new URLSearchParams(window.location.search);
const hasLegacyNewsFilters = ["q", "topic", "technology", "source", "sort", "page"]
  .some((name) => searchParams.has(name));
const path = requestedPath === "/welcome" ? "/"
  : requestedPath === "/" && hasLegacyNewsFilters ? "/news"
  : requestedPath;
if (path !== requestedPath) {
  window.history.replaceState(null, "", path + window.location.search + window.location.hash);
}
const discoverRoute = path === "/explore/projects" || path === "/explore/blogs";
const articleRoute = /^\/articles\/(\d+)$/.exec(path);
const routes = [
  { path: "/", label: "Home" },
  { path: "/news", label: "News" },
  { path: "/technologies", label: "Explore" },
  { path: "/trends", label: "Tech trends" },
  { path: "/bookmarks", label: "Bookmarks" },
];

function Brand() {
  return <a href="/" className="wordmark">
    <span className="brand-mark" aria-hidden="true" />
    ReadX
  </a>;
}

function SiteHeader({ overHero }: { overHero: boolean }) {
  const [signedIn, setSignedIn] = useState<boolean | null>(null);
  const [signingOut, setSigningOut] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const request = new AbortController();
    authRequest("me", { signal: request.signal })
      .then((response) => setSignedIn(response.ok ? true : response.status === 401 ? false : null))
      .catch(() => {});
    return () => request.abort();
  }, []);

  async function signOut() {
    setSigningOut(true);
    setError("");
    try {
      const response = await authRequest("logout", { method: "POST" });
      if (!response.ok) throw new Error(await errorMessage(response));
      window.location.assign("/");
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not sign out.");
      setSigningOut(false);
    }
  }

  return <AppBar
    className={overHero ? "site-header site-header-over-hero" : "site-header"}
    position={overHero ? "absolute" : "static"}
    color="transparent"
    elevation={0}
    sx={{
      color: overHero ? "var(--masthead-text)" : "var(--ink)",
      background: overHero ? "transparent" : "var(--paper)",
      borderBottom: overHero ? 0 : "1px solid var(--color-slate-200)",
    }}
  >
    <a href="#main-content" className="skip-link">Skip to content</a>
    <div className="site-header-inner">
      <Brand />
      <nav aria-label="Main navigation" className="site-nav">
        {routes.map((route) => (
          <a className="site-nav-link" key={route.path} href={route.path}
            aria-current={route.path === path || (route.path === "/technologies" && discoverRoute) ? "page" : undefined}>{route.label}</a>
        ))}
      </nav>
      <div className="site-session">
        {signedIn ? (
          <Button className="site-session-link" color="inherit" variant="outlined" disableRipple type="button" disabled={signingOut} onClick={signOut}>
            {signingOut ? "Signing out…" : "Sign out"}
          </Button>
        ) : signedIn === false ? (
          <Button className="site-session-link" color="inherit" variant="outlined" disableRipple href="/account">Sign in</Button>
        ) : null}
        {error && <p className="site-session-error" role="alert">{error}</p>}
      </div>
    </div>
  </AppBar>;
}

function SiteFooter() {
  return <footer className="site-footer">
    <div className="site-footer-inner">
      <div className="footer-brand">
        <Brand />
        <p>Technology news for developers and CS students. Follow software releases, emerging tools, and what’s changing across tech.</p>
      </div>
      <nav aria-label="Read">
        <h2>Read</h2>
        <ul>
          <li><a href="/news">Latest news</a></li>
          <li><a href="/bookmarks">Bookmarks</a></li>
        </ul>
      </nav>
      <nav aria-label="Discover">
        <h2>Discover</h2>
        <ul>
          <li><a href="/technologies">Explore technologies</a></li>
          <li><a href="/explore/projects">GitHub projects</a></li>
          <li><a href="/explore/blogs">Tech blogs</a></li>
          <li><a href="/trends">Tech trends</a></li>
          <li><a href="/">Home</a></li>
        </ul>
      </nav>
      <p className="footer-copyright">© {new Date().getFullYear()} ReadX</p>
    </div>
  </footer>;
}


let screen = <NewsHome />;
if (path === "/") screen = <WelcomePage />;
if (articleRoute) screen = <ArticlePage id={articleRoute[1]} />;
if (path === "/trends") screen = <TrendsPage />;
if (path === "/technologies") screen = <TechnologiesPage />;
if (discoverRoute) screen = <DiscoverPage kind={path.endsWith("/projects") ? "projects" : "blogs"} />;
if (path === "/bookmarks") screen = <BookmarksPage />;
if (path === "/account") screen = <AccountPage />;
if (!articleRoute && !discoverRoute && path !== "/account" && !routes.some((route) => route.path === path)) {
  screen = <main id="main-content" className="mx-auto max-w-4xl p-5">
    <h1 className="text-2xl font-semibold">Page not found</h1>
    <a className="underline" href="/news">Back to news</a>
  </main>;
}
createRoot(document.getElementById("root")!).render(<><SiteHeader overHero={path === "/"} />{screen}<SiteFooter /></>);

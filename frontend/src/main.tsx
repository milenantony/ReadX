import { useEffect, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import { NewsFeed } from "./NewsFeed";
import { ArticlePage } from "./ArticlePage";
import { TrendsPage } from "./TrendsPage";
import { BookmarksPage } from "./BookmarkPages";
import { TechnologiesPage } from "./TechnologiesPage";
import "./index.css";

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
        if (next && /^\/(?:bookmarks|articles\/\d+)?$/.test(next)) {
          window.location.assign(next);
          return;
        }
        setAccount(await response.json());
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
      setAccount(null);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not sign out.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main id="main-content" className="mx-auto max-w-md space-y-4 px-4 py-6 sm:px-6">
      <h1 className="text-2xl font-semibold">Account</h1>
      {error && <p role="alert">{error}</p>}
      {notice && !account && <p role="status">{notice}</p>}
      {loading ? <p role="status">Checking session…</p> : account ? (
        <section className="space-y-3">
          <h2 className="font-semibold">Your account</h2>
          <p>Signed in as {account.email}</p>
          <button className="rounded border px-3 py-1" disabled={busy} onClick={signOut}>Sign out</button>
        </section>
      ) : (
        <>
          <h2 className="font-semibold">{mode === "login" ? "Sign in" : "Create an account"}</h2>
          <form key={mode} className="space-y-3" onSubmit={submit}>
            <label className="block">Email
              <input className="block w-full rounded border p-2" name="email" type="email" autoComplete="email" maxLength={254} required />
            </label>
            <label className="block">Password
              <input className="block w-full rounded border p-2" name="password" type="password" autoComplete={mode === "register" ? "new-password" : "current-password"} minLength={8} maxLength={128} required />
            </label>
            <button className="rounded border px-3 py-1" disabled={busy} type="submit">
              {mode === "login" ? "Sign in" : "Register"}
            </button>
          </form>
          <button className="underline" disabled={busy} onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setError("");
            setNotice("");
          }}>
            {mode === "login" ? "Create an account" : "Back to sign in"}
          </button>
        </>
      )}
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
  return <main id="main-content" className="mx-auto max-w-4xl px-4 py-6 sm:px-6">
    <h1 className="mb-4 text-2xl font-semibold">News feed</h1>
    <NewsFeed signedIn={signedIn} />
  </main>;
}

const path = window.location.pathname.replace(/\/$/, "") || "/";
const articleRoute = /^\/articles\/(\d+)$/.exec(path);
const routes = [
  { path: "/", label: "News" },
  { path: "/technologies", label: "Explore" },
  { path: "/trends", label: "Tech trends" },
  { path: "/bookmarks", label: "Bookmarks" },
  { path: "/account", label: "Account" },
];

function SiteHeader() {
  return <header className="border-b border-slate-300 bg-white">
    <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:z-10 focus:bg-white focus:p-2">Skip to content</a>
    <div className="mx-auto flex max-w-4xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
      <a href="/" className="text-xl font-semibold">ReadX</a>
      <nav aria-label="Main navigation" className="flex flex-wrap gap-1 text-sm font-medium">
        {routes.map((route) => (
          <a className="rounded-md px-2 py-2 hover:bg-slate-100 aria-[current=page]:bg-slate-900 aria-[current=page]:text-white"
            key={route.path} href={route.path} aria-current={route.path === path ? "page" : undefined}>{route.label}</a>
        ))}
      </nav>
    </div>
  </header>;
}

let screen = <NewsHome />;
if (articleRoute) screen = <ArticlePage id={articleRoute[1]} />;
if (path === "/trends") screen = <TrendsPage />;
if (path === "/technologies") screen = <TechnologiesPage />;
if (path === "/bookmarks") screen = <BookmarksPage />;
if (path === "/account") screen = <AccountPage />;
if (!articleRoute && !routes.some((route) => route.path === path)) {
  screen = <main id="main-content" className="mx-auto max-w-4xl p-5">
    <h1 className="text-2xl font-semibold">Page not found</h1>
    <a className="underline" href="/">Back to news</a>
  </main>;
}
createRoot(document.getElementById("root")!).render(<><SiteHeader />{screen}</>);

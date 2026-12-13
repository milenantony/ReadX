import { useEffect, useState } from "react";
import { ArticleList, Pagination, type ArticlePage } from "./ArticleList";

export function BookmarkButton({ id }: { id: number }) {
  const [saved, setSaved] = useState<boolean | null>(null);
  const [needsAccount, setNeedsAccount] = useState(false);
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const request = new AbortController();
    fetch(`/api/me/bookmarks/${id}`, { signal: request.signal })
      .then(async (response) => {
        if (response.status === 401) { setNeedsAccount(true); return; }
        if (!response.ok) throw new Error("Bookmark status unavailable");
        setSaved((await response.json()).saved);
      })
      .catch(() => { if (!request.signal.aborted) setError(true); });
    return () => request.abort();
  }, [id, attempt]);

  async function toggle() {
    setBusy(true);
    setError(false);
    try {
      const response = await fetch(`/api/me/bookmarks/${id}`, { method: saved ? "DELETE" : "PUT" });
      if (response.status === 401) { setNeedsAccount(true); return; }
      if (!response.ok) throw new Error("Bookmark update failed");
      setSaved(!saved);
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  if (needsAccount) return <a className="text-sm underline" href={`/account?next=/articles/${id}`}>Sign in to save</a>;
  return (
    <div>
      {saved !== null && <button className="rounded-md border border-slate-400 px-3 py-2" disabled={busy} onClick={toggle}>
        {saved ? "Remove bookmark" : "Save bookmark"}
      </button>}
      {error && <p role="alert" className="mt-2 text-sm">Could not {saved === null ? "check" : "update"} this bookmark.
        {saved === null && <> <button className="underline" onClick={() => { setError(false); setAttempt(attempt + 1); }}>Retry</button></>}
      </p>}
    </div>
  );
}

export function BookmarksPage() {
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<ArticlePage | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<"loading" | "ready" | "error" | "signed-out">("loading");
  const [removing, setRemoving] = useState<number | null>(null);
  const [removeError, setRemoveError] = useState(false);

  useEffect(() => {
    const request = new AbortController();
    setState("loading");
    fetch(`/api/me/bookmarks?page=${page}`, { signal: request.signal })
      .then(async (response) => {
        if (response.status === 401) { setState("signed-out"); return; }
        if (!response.ok) throw new Error("Bookmark list unavailable");
        const data: ArticlePage = await response.json();
        if (page > 1 && data.items.length === 0) { setPage(page - 1); return; }
        setResult(data);
        setState("ready");
      })
      .catch(() => { if (!request.signal.aborted) setState("error"); });
    return () => request.abort();
  }, [page, attempt]);

  async function remove(id: number) {
    setRemoving(id);
    setRemoveError(false);
    try {
      const response = await fetch(`/api/me/bookmarks/${id}`, { method: "DELETE" });
      if (response.status === 401) { setState("signed-out"); return; }
      if (!response.ok) throw new Error("Bookmark removal failed");
      setAttempt((value) => value + 1);
    } catch {
      setRemoveError(true);
    } finally {
      setRemoving(null);
    }
  }

  return (
    <main id="main-content" className="mx-auto max-w-4xl space-y-4 px-4 py-6 sm:px-6">
      <div className="page-banner"><h1>Bookmarks</h1></div>
      {state === "loading" && <p role="status">Loading bookmarks…</p>}
      {state === "signed-out" && <p><a className="underline" href="/account?next=/bookmarks">Sign in</a> to see your bookmarks.</p>}
      {state === "error" && <p role="alert">Could not load bookmarks. <button className="underline" onClick={() => setAttempt(attempt + 1)}>Try again</button></p>}
      {removeError && <p role="alert">Could not remove the bookmark.</p>}
      {state === "ready" && result && (
        <>
          {result.items.length === 0 && <p>No bookmarks yet. <a className="underline" href="/news">Browse news</a> to save an article.</p>}
          <ArticleList articles={result.items} action={(article) => (
            <button className="text-sm underline" disabled={removing !== null} onClick={() => remove(article.id)}>
              Remove bookmark<span className="sr-only"> for {article.title}</span>
            </button>
          )} />
          <Pagination page={page} hasNext={result.has_next} onChange={setPage} label="Bookmark pagination" />
        </>
      )}
    </main>
  );
}

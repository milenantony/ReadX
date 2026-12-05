import { useEffect, useState } from "react";
import type { Tag } from "./Preferences";

export function TechnologiesPage() {
  const [tags, setTags] = useState<Tag[] | null>(null);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [query, setQuery] = useState("");

  useEffect(() => {
    const request = new AbortController();
    setError(false);
    fetch("/api/tags", { signal: request.signal }).then(async (response) => {
      if (!response.ok) throw new Error("Catalog unavailable");
      setTags(await response.json());
    }).catch(() => { if (!request.signal.aborted) setError(true); });
    return () => request.abort();
  }, [attempt]);
  const term = query.trim().toLowerCase();

  return (
    <main id="main-content" className="mx-auto max-w-4xl space-y-5 px-4 py-6 sm:px-6">
      <h1 className="text-2xl font-semibold">Explore technologies</h1>
      <label className="block max-w-sm font-medium">Find a technology or topic
        <input type="search" value={query} onChange={(event) => setQuery(event.target.value)}
          className="mt-1 block w-full rounded-md border border-slate-400 bg-white p-2" />
      </label>
      {error ? <p role="alert">Could not load the catalog. <button className="underline" onClick={() => setAttempt(attempt + 1)}>Try again</button></p> :
        !tags ? <p role="status">Loading catalog…</p> : (
          (["technology", "topic"] as const).map((kind) => {
            const filtered = tags.filter((tag) => tag.kind === kind && (tag.name.toLowerCase().includes(term) || tag.slug.includes(term)));
            return <section key={kind} className="space-y-2" aria-labelledby={`explore-${kind}`}>
              <h2 id={`explore-${kind}`} className="text-lg font-semibold">{kind === "topic" ? "Topics" : "Technologies"}</h2>
              {filtered.length ? (
                <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {filtered.map((tag) => <li key={tag.id}>
                    <a className="block rounded-lg border border-slate-300 bg-white p-3 font-medium underline"
                      href={`/?${kind}=${encodeURIComponent(tag.slug)}`}>{tag.name}</a>
                  </li>)}
                </ul>
              ) : <p>No matching {kind === "topic" ? "topics" : "technologies"}.</p>}
            </section>;
          })
        )}
    </main>
  );
}

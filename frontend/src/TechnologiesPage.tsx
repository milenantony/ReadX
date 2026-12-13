import { useEffect, useState } from "react";
import type { Tag } from "./Preferences";
import { ExploreNav } from "./DiscoverPage";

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
    <main id="main-content" className="discovery-page">
      <ExploreNav active="topics" />
      <div className="page-banner"><h1>Explore technologies</h1></div>
      <div className="discovery-toolbar"><label>Find a technology or topic
        <input type="search" value={query} onChange={(event) => setQuery(event.target.value)}
          className="mt-1 block w-full rounded-md border border-slate-400 bg-surface p-2" />
      </label></div>
      {error ? <p role="alert">Could not load the catalog. <button className="underline" onClick={() => setAttempt(attempt + 1)}>Try again</button></p> :
        !tags ? <p role="status">Loading catalog…</p> : (
          (["technology", "topic"] as const).map((kind) => {
            const filtered = tags.filter((tag) => tag.kind === kind && (tag.name.toLowerCase().includes(term) || tag.slug.includes(term)));
            return <section key={kind} className="catalog-section" aria-labelledby={`explore-${kind}`}>
              <h2 id={`explore-${kind}`}>{kind === "topic" ? "Topics" : "Technologies"}</h2>
              {filtered.length ? (
                <ul className="catalog-grid">
                  {filtered.map((tag) => <li key={tag.id}>
                    <a href={`/news?${kind}=${encodeURIComponent(tag.slug)}`}>{tag.name}<span aria-hidden="true">→</span></a>
                  </li>)}
                </ul>
              ) : <p>No matching {kind === "topic" ? "topics" : "technologies"}.</p>}
            </section>;
          })
        )}
    </main>
  );
}

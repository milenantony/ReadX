import { useEffect, useState } from "react";
import { Preferences, type Tag } from "./Preferences";
import { ArticleList, Pagination, type ArticlePage } from "./ArticleList";

type Source = { slug: string; name: string };
async function readJson<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error("Request failed");
  return response.json();
}

const initialFilters = new URLSearchParams(window.location.search);
const initialPage = Number(initialFilters.get("page"));

export function NewsFeed({ signedIn }: { signedIn: boolean }) {
  const [sources, setSources] = useState<Source[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);
  const [topic, setTopic] = useState(initialFilters.get("topic")?.slice(0, 40) ?? "");
  const [technology, setTechnology] = useState(initialFilters.get("technology")?.slice(0, 40) ?? "");
  const [personal, setPersonal] = useState(false);
  const [savedVersion, setSavedVersion] = useState(0);
  const [sourceError, setSourceError] = useState(false);
  const [source, setSource] = useState(initialFilters.get("source")?.slice(0, 40) ?? "");
  const [sort, setSort] = useState(initialFilters.get("sort") === "oldest" ? "oldest" : "newest");
  const [query, setQuery] = useState(initialFilters.get("q")?.slice(0, 120) ?? "");
  const [searchInput, setSearchInput] = useState(query);
  const [page, setPage] = useState(Number.isInteger(initialPage) && initialPage >= 1 && initialPage <= 10000 ? initialPage : 1);
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<ArticlePage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    const request = new AbortController();
    setSourceError(false);
    Promise.all([
      readJson<Source[]>("/api/sources?readable=true", request.signal),
      readJson<Tag[]>("/api/tags", request.signal),
    ]).then(([publishers, catalog]) => { setSources(publishers); setTags(catalog); })
      .catch(() => { if (!request.signal.aborted) setSourceError(true); });
    return () => request.abort();
  }, [attempt]);

  useEffect(() => {
    const request = new AbortController();
    const params = new URLSearchParams({ page: String(page) });
    if (!personal) {
      params.set("sort", sort);
      if (source) params.set("source", source);
      if (topic) params.set("topic", topic);
      if (technology) params.set("technology", technology);
      if (query) params.set("q", query);
      const saved = new URLSearchParams(params);
      if (page === 1) saved.delete("page");
      if (sort === "newest") saved.delete("sort");
      const search = saved.toString();
      window.history.replaceState(null, "", search ? `/news?${search}` : "/news");
    }
    params.set("readable", "true");
    setLoading(true);
    setError(false);
    const path = personal ? "/api/me/feed" : "/api/articles";
    readJson<ArticlePage>(`${path}?${params}`, request.signal)
      .then(setResult)
      .catch(() => { if (!request.signal.aborted) setError(true); })
      .finally(() => { if (!request.signal.aborted) setLoading(false); });
    return () => request.abort();
  }, [source, topic, technology, personal, sort, query, page, attempt, savedVersion]);

  const filters = [
    { label: "Topic", initial: "All topics", value: topic, set: setTopic, options: tags.filter((tag) => tag.kind === "topic") },
    { label: "Technology", initial: "All technologies", value: technology, set: setTechnology, options: tags.filter((tag) => tag.kind === "technology") },
    { label: "Publisher", initial: "All publishers", value: source, set: setSource, options: sources },
    { label: "Sort", initial: "", value: sort, set: setSort, options: [
      { slug: "newest", name: "Newest first" }, { slug: "oldest", name: "Oldest first" },
    ] },
  ];

  return (
    <section aria-labelledby="news-heading" className="news-feed">
      <div className="page-banner">
        <h1>News feed</h1>
        <p>Read technology news, release notes, and source-backed briefs in ReadX.</p>
        <a className="brief-link" href="/news?source=readx-briefs">Company briefs <span aria-hidden="true">→</span></a>
      </div>
      {signedIn && <div className="flex gap-2" role="group" aria-label="News views">
        {[false, true].map((value) => (
          <button key={String(value)} className="ui-button"
            aria-pressed={personal === value} onClick={() => { setPersonal(value); setPage(1); }}>
            {value ? "For you" : "All news"}
          </button>
        ))}
      </div>}
      {personal ? <Preferences tags={tags} onSaved={() => {
        setPage(1);
        setSavedVersion((version) => version + 1);
      }} /> : (
        <div className="feed-controls">
          <form role="search" className="flex flex-wrap items-end gap-2" onSubmit={(event) => {
            event.preventDefault();
            setQuery(searchInput.trim());
            setPage(1);
          }}>
            <label className="min-w-0 grow basis-52 text-sm font-medium">Search news
              <input type="search" maxLength={120} value={searchInput} onChange={(event) => setSearchInput(event.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-400 bg-surface p-2 text-base" />
            </label>
            <button className="ui-button ui-button-primary">Search</button>
            {query && <button type="button" className="ui-button"
              onClick={() => { setSearchInput(""); setQuery(""); setPage(1); }}>Clear search</button>}
          </form>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {filters.map(({ label, initial, value, set, options }) => (
            <label className="min-w-0 text-sm font-medium" key={label}>{label}
              <select className="mt-1 block w-full rounded-md border border-slate-400 bg-surface px-2 py-2 text-base"
                value={value} onChange={(event) => { set(event.target.value); setPage(1); }}>
                {initial && <option value="">{initial}</option>}
                {options.map(({ slug, name }) => <option key={slug} value={slug}>{name}</option>)}
              </select>
            </label>
          ))}
          </div>
        </div>
      )}
      {(error || sourceError) && (
        <div>
          <p role="alert">{error ? "Could not load the news feed." : "Could not load the feed filters."}</p>
          <button className="underline" onClick={() => setAttempt(attempt + 1)}>Try again</button>
        </div>
      )}
      <div className="feed-results" aria-busy={loading}>
        <h2 id="news-heading" className="results-heading">Technology news</h2>
        {loading && <p>Loading news…</p>}
        {!loading && !error && result && (
          <>
            {result.items.length === 0 && <p>{personal ? "No matching articles. Follow more topics or technologies to see updates." : "No articles found. Try a different search or filter."}</p>}
            <ArticleList articles={result.items} editorial lead={
              !personal && page === 1 && sort === "newest" && !query && !source && !topic && !technology
            } />
            <Pagination page={result.page} hasNext={result.has_next} onChange={setPage} label="News pagination" />
          </>
        )}
      </div>
    </section>
  );
}

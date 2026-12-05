import { useEffect, useState } from "react";
import type { Article } from "./ArticleList";
import { BookmarkButton } from "./BookmarkPages";

type Detail = Article & {
  feed_text: string | null;
  license_url: string | null;
  enrichment?: {
    summary: string;
    explanation: string | null;
    provider: "gemini" | "extractive";
    topics: string[];
    technologies: string[];
  } | null;
};
type ArticleState = { article: Detail } | { error: "missing" | "unavailable" } | null;

export function ArticlePage({ id }: { id: string }) {
  const [state, setState] = useState<ArticleState>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const request = new AbortController();
    setState(null);
    fetch(`/api/articles/${id}`, { signal: request.signal })
      .then(async (response) => {
        if (response.status === 404 || response.status === 422) {
          setState({ error: "missing" });
          return;
        }
        if (!response.ok) throw new Error("Article request failed");
        const article: Detail = await response.json();
        document.title = `${article.title} | ReadX`;
        setState({ article });
      })
      .catch(() => { if (!request.signal.aborted) setState({ error: "unavailable" }); });
    return () => request.abort();
  }, [id, attempt]);

  return (
    <main id="main-content" className="mx-auto max-w-3xl px-4 py-5 sm:px-6">
      <header className="mb-6 border-b border-slate-300 pb-4">
        <a className="font-medium underline" href="/">Back to news</a>
      </header>
      {!state && <p role="status">Loading article…</p>}
      {state && "error" in state && (
        <>
          <h1 className="text-2xl font-semibold">{state.error === "missing" ? "Article not found" : "Could not load the article"}</h1>
          {state.error === "unavailable" && (
            <button className="mt-3 underline" onClick={() => setAttempt(attempt + 1)}>Try again</button>
          )}
        </>
      )}
      {state && "article" in state && <ArticleStory article={state.article} />}
    </main>
  );
}

function ArticleStory({ article }: { article: Detail }) {
  const enrichment = article.enrichment;
  return (
    <article className="space-y-5 rounded-md border border-slate-300 bg-white p-5 sm:p-8">
      <header className="space-y-2">
        <h1 className="wrap-break-word text-2xl font-semibold sm:text-3xl">{article.title}</h1>
        <p className="text-slate-700">
          {article.source.name}
          {article.published_at && <> · <time dateTime={article.published_at}>
            {new Date(article.published_at).toLocaleDateString(undefined, { dateStyle: "long" })}
          </time></>}
        </p>
        {article.tags.length > 0 && <ul aria-label="Article tags" className="flex flex-wrap gap-1.5">
          {article.tags.map((tag) => <li className="rounded bg-slate-100 px-2 py-1 text-sm" key={tag.id}>{tag.name}</li>)}
        </ul>}
        <BookmarkButton id={article.id} />
      </header>
      {enrichment && (
        <section className="space-y-2 rounded-md bg-slate-50 p-4" aria-labelledby="article-summary">
          <h2 className="font-semibold" id="article-summary">
            {enrichment.provider === "gemini" ? "AI summary" : "Publisher highlights"}
          </h2>
          <p className="whitespace-pre-wrap">{enrichment.summary}</p>
          {enrichment.explanation && <>
            <h3 className="font-semibold">Technical explanation</h3>
            <p className="whitespace-pre-wrap">{enrichment.explanation}</p>
          </>}
          {[...enrichment.topics, ...enrichment.technologies].length > 0 && (
            <p className="text-sm text-slate-700">AI tags · {[...enrichment.topics, ...enrichment.technologies].join(", ")}</p>
          )}
        </section>
      )}
      {article.feed_text ? (
        <section className="space-y-3" aria-labelledby="article-content">
          <h2 id="article-content" className="font-semibold">From the publisher’s feed</h2>
          <div className="whitespace-pre-wrap wrap-break-word leading-relaxed">{article.feed_text}</div>
          {article.license_url && (
            <p className="text-sm text-slate-700">
              Kubernetes Authors · <a className="underline" href={article.license_url}>CC BY 4.0</a> · Formatted as plain text
            </p>
          )}
        </section>
      ) : <p className="text-slate-700">Read the full story at the publisher using the reference below.</p>}
      <footer className="space-y-2 border-t border-slate-300 pt-4">
        <h2 className="font-semibold">Reference</h2>
        <a className="font-medium underline" href={article.original_url}>Read the original on {article.source.name}</a>
      </footer>
    </article>
  );
}

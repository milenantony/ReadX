import { useEffect, useState } from "react";
import type { Article } from "./ArticleList";
import { BookmarkButton } from "./BookmarkPages";
import "./article-reader.css";

type Detail = Article & {
  feed_text: string | null;
  license_url: string | null;
  feed_assets?: {
    images: { url: string; alt: string }[];
    links: { url: string; label: string }[];
  } | null;
  summary_eligible?: boolean;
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
    <main id="main-content" className="reader-page">
      <header className="reader-nav">
        <a className="font-medium underline" href="/news">Back to news</a>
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
  const [summaryOpen, setSummaryOpen] = useState(false);
  const [enrichment, setEnrichment] = useState(article.enrichment);
  const [generating, setGenerating] = useState(false);
  const [summaryError, setSummaryError] = useState("");
  const [signInRequired, setSignInRequired] = useState(false);

  async function generateSummary() {
    setGenerating(true);
    setSummaryError("");
    setSignInRequired(false);
    try {
      const response = await fetch(`/api/me/articles/${article.id}/summary`, { method: "POST" });
      if (response.status === 401) {
        setSignInRequired(true);
        return;
      }
      if (!response.ok) {
        const failure = await response.json().catch(() => null);
        throw new Error(typeof failure?.detail === "string" ? failure.detail : "Could not generate the summary.");
      }
      setEnrichment(await response.json());
    } catch (error) {
      setSummaryError(error instanceof Error ? error.message : "Could not generate the summary.");
    } finally {
      setGenerating(false);
    }
  }

  function toggleSummary() {
    setSummaryOpen(!summaryOpen);
    if (!summaryOpen && article.summary_eligible && enrichment?.provider !== "gemini" && !generating) {
      void generateSummary();
    }
  }
  const images = article.feed_assets?.images ?? [];
  const links = article.feed_assets?.links ?? [];
  return (
    <article className="reader-story">
      <header className="reader-heading">
        <p className="story-meta">
          {article.source.name}
          {article.published_at && <> · <time dateTime={article.published_at}>
            {new Date(article.published_at).toLocaleDateString(undefined, { dateStyle: "long" })}
          </time></>}
        </p>
        <h1>{article.title}</h1>
        {article.tags.length > 0 && <ul aria-label="Article tags" className="story-tags">
          {article.tags.map((tag) => <li className="story-tag" key={tag.id}>{tag.name}</li>)}
        </ul>}
        <div className="reader-actions">
          <button className="ui-button ui-button-primary" type="button" aria-expanded={summaryOpen}
            aria-controls="article-summary" onClick={toggleSummary}>
            {summaryOpen ? "Hide AI summary" : "AI summarizer"}
          </button>
          <BookmarkButton id={article.id} />
        </div>
      </header>
      <section id="article-summary" className="reader-summary" aria-labelledby="summary-heading" hidden={!summaryOpen}>
        <h2 id="summary-heading" className="font-semibold">AI summary</h2>
        {enrichment?.provider === "gemini" ? (
          <>
            <StoryText text={enrichment.summary} />
            {enrichment.explanation && <>
              <h3 className="font-semibold">Technical explanation</h3>
              <StoryText text={enrichment.explanation} />
            </>}
          </>
        ) : generating ? <p role="status">Generating an AI summary…</p>
          : signInRequired ? <p><a className="underline" href={`/account?next=/articles/${article.id}`}>Sign in</a> to generate a summary.</p>
          : summaryError ? <>
            <p role="alert">{summaryError}</p>
            <button className="ui-button reader-summary-retry" type="button" onClick={generateSummary}>Try again</button>
          </> : <p>An AI summary is unavailable for this story.</p>}
        {enrichment?.provider === "extractive" && <>
          <h3 className="font-semibold">Publisher highlights</h3>
          <StoryText text={enrichment.summary} />
        </>}
      </section>

      {images.length > 0 && (
        <section className="reader-media" aria-labelledby="article-images">
          <h2 id="article-images" className="font-semibold">Publisher images</h2>
          <div className="reader-image-grid">
            {images.map((image) => <PublisherImage key={image.url} image={image} />)}
          </div>
        </section>
      )}
      {article.feed_text ? (
        <section className="reader-content" aria-labelledby="article-content">
          <h2 id="article-content" className="font-semibold">{article.source.slug === "readx-briefs" ? "ReadX brief" : article.source.slug.endsWith("-status") ? "Reported incident details" : "From the publisher’s feed"}</h2>
          <StoryText text={article.feed_text} />
          {article.license_url && (
            <p className="text-sm text-slate-700">
              {article.source.slug === "rust" ? "The Rust Project Developers" : "Kubernetes Authors"} · <a className="underline" href={article.license_url}>{article.source.slug === "rust" ? "MIT license" : "CC BY 4.0"}</a> · Text reformatted for ReadX
            </p>
          )}
        </section>
      ) : <p className="text-slate-700">ReadX has the headline and source for this story. No article text is available in ReadX.</p>}
      <footer className="reader-reference">
        <h2 className="font-semibold">Source and references</h2>
        <ul>
          <li><a className="font-medium underline" href={article.original_url}>{article.source.slug === "readx-briefs" ? "Read the primary source" : "Read the original on " + article.source.name}</a></li>
          {links.map((link) => (
            <li key={link.url}><a className="underline" href={link.url}>{link.label}</a></li>
          ))}
        </ul>
      </footer>
    </article>
  );
}

function StoryText({ text }: { text: string }) {
  return <div className="reader-prose">
    {text.trim().split(/^[\t ]*```[\t ]*\r?$/m).map((part, index) => (
      index % 2 ? <pre key={index}><code>{part.replace(/^\r?\n|\r?\n$/g, "")}</code></pre> :
        part.split(/\r?\n[\t ]*\r?\n+/).map((block, blockIndex) => {
          const paragraph = block.trim();
          if (!paragraph) return null;
          if (paragraph.startsWith("## ")) return <h3 key={blockIndex}>{paragraph.slice(3)}</h3>;
          return <p key={blockIndex}>{paragraph}</p>;
        })
    ))}
  </div>;
}

function PublisherImage({ image }: { image: { url: string; alt: string } }) {
  const [failed, setFailed] = useState(false);
  if (failed) return null;
  return <figure>
    <img src={image.url} alt={image.alt} loading="lazy" decoding="async"
      referrerPolicy="no-referrer" onError={() => setFailed(true)} />
  </figure>;
}
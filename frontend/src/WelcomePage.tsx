import { useEffect, useState } from "react";
import type { Article, ArticlePage } from "./ArticleList";
import readingImage from "./assets/readx-reading.webp";
import hero4k from "./assets/readx-copper-hero-3840.webp";
import heroDesktop from "./assets/readx-copper-hero-1920.webp";
import heroSmall from "./assets/readx-copper-hero-960.webp";
import "./welcome.css";

const paths = [
  { title: "Explore GitHub projects", description: "Browse top-starred repositories by programming language.", href: "/explore/projects" },
  { title: "Discover tech blogs", description: "Find popular developer posts about tools, practices, and skills.", href: "/explore/blogs" },
  { title: "Save stories", description: "Bookmark useful articles and come back to them when you need them.", href: "/bookmarks" },
];

export function WelcomePage() {
  const [articles, setArticles] = useState<Article[] | null>(null);

  useEffect(() => {
    document.title = "ReadX | Technology news for developers";
    const request = new AbortController();
    fetch("/api/articles?page=1&page_size=3&sort=newest&readable=true", { signal: request.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("Feed unavailable");
        const result: ArticlePage = await response.json();
        setArticles(result.items);
      })
      .catch(() => {
        if (!request.signal.aborted) setArticles([]);
      });
    return () => request.abort();
  }, []);

  return (
    <main id="main-content" className="welcome">
      <section className="welcome-hero" aria-labelledby="welcome-title">
        <img className="welcome-hero-image" src={heroDesktop}
          srcSet={heroSmall + " 960w, " + heroDesktop + " 1920w, " + hero4k + " 3840w"}
          sizes="(max-width: 46rem) 960px, 100vw" alt="" width={3840} height={2160} fetchPriority="high" />
        <div className="welcome-frame welcome-hero-grid">
          <div className="welcome-intro">
            <h1 id="welcome-title">Technology moves fast. <em>Read what matters.</em></h1>
            <p>Follow software releases, emerging stacks, and the stories shaping tech. A technology news reader for developers and CS students.</p>
            <div className="welcome-actions">
              <a className="welcome-cta" href="/news">Browse the news <span aria-hidden="true">→</span></a>
              <a className="welcome-secondary" href="/technologies">Explore topics</a>
            </div>
          </div>

        </div>
      </section>
      <section className="welcome-edition welcome-frame" aria-labelledby="preview-title">
          <div className="welcome-preview">
            <h2 id="preview-title">Latest from the feed</h2>
            {articles?.length ? (
              <ul>
                {articles.map((article) => (
                  <li key={article.id}>
                    <p>{article.source.name}</p>
                    <a href={`/articles/${article.id}`}>{article.title}</a>
                  </li>
                ))}
              </ul>
            ) : <p role="status">{articles === null ? "Loading headlines…" : "No headlines to show here right now."}</p>}
            <a className="welcome-preview-link" href="/news">View all news <span aria-hidden="true">→</span></a>
          </div>
      </section>
      <section className="welcome-features welcome-frame" aria-labelledby="features-title">
        <h2 id="features-title">Follow what matters to you.</h2>
        <ul>
          {paths.map((item) => (
            <li key={item.href}>
              <a href={item.href}>
                <h3>{item.title} <span aria-hidden="true">→</span></h3>
                <p>{item.description}</p>
              </a>
            </li>
          ))}
        </ul>
      </section>
      <section className="welcome-coverage welcome-frame" aria-labelledby="coverage-title">
        <h2 id="coverage-title">What you’ll find in ReadX</h2>
        <dl>
          <div><dt>Software releases</dt><dd>See what changed in the languages, libraries, and tools you use.</dd></div>
          <div><dt>AI and emerging stacks</dt><dd>Follow new models, developer tools, and approaches worth exploring.</dd></div>
          <div><dt>Industry and infrastructure</dt><dd>Keep up with outages and company developments that affect how teams work.</dd></div>
        </dl>
      </section>
      <section className="welcome-join welcome-frame" aria-labelledby="join-title">
        <img className="welcome-join-image" src={readingImage} alt="" width={720} height={480} loading="lazy" />
        <div>
          <h2 id="join-title">Make the feed yours.</h2>
          <p>Follow technologies to personalize your feed and keep useful articles in your bookmarks.</p>

        </div>
      </section>
    </main>
  );
}

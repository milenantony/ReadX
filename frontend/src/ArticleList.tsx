import type { ReactNode } from "react";
import type { Tag } from "./Preferences";

export type Article = {
  id: number;
  title: string;
  original_url: string;
  published_at: string | null;
  source: { slug: string; name: string };
  tags: Tag[];
  preview?: string | null;
};

export type ArticlePage = { items: Article[]; page: number; has_next: boolean };

const publicationDate = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

export function ArticleList({ articles, action, editorial = false, lead = false }: {
  articles: Article[];
  action?: (article: Article) => ReactNode;
  editorial?: boolean;
  lead?: boolean;
}) {
  if (!articles.length) return null;
  return (
    <ul className={editorial ? "story-list editorial-list" : "story-list"}>
      {articles.map((article, index) => (
        <li key={article.id} className={lead && index === 0 ? "story-row editorial-lead" : "story-row"}>
          <article>
            <p className="story-meta">
              {article.source.name}
              {article.published_at && <> · <time dateTime={article.published_at}>
                {publicationDate.format(new Date(article.published_at))}
              </time></>}
            </p>
            <h3 className="story-title">
              <a href={`/articles/${article.id}`}>{article.title}</a>
            </h3>
            {editorial && article.preview && <p className="story-preview">{article.preview}</p>}
            {article.tags.length > 0 && <ul aria-label="Article tags" className="story-tags">
              {article.tags.map((tag) => <li className="story-tag" key={tag.id}>{tag.name}</li>)}
            </ul>}
            {action && <div className="story-action">{action(article)}</div>}
          </article>
        </li>
      ))}
    </ul>
  );
}

export function Pagination({ page, hasNext, onChange, label }: {
  page: number; hasNext: boolean; onChange: (page: number) => void; label: string;
}) {
  if (page === 1 && !hasNext) return null;
  return (
    <nav className="mt-4 flex items-center gap-3" aria-label={label}>
      <button className="ui-button" disabled={page === 1} onClick={() => onChange(page - 1)}>
        Previous
      </button>
      <span>Page {page}</span>
      <button className="ui-button" disabled={!hasNext} onClick={() => onChange(page + 1)}>
        Next
      </button>
    </nav>
  );
}

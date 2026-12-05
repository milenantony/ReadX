import type { ReactNode } from "react";
import type { Tag } from "./Preferences";

export type Article = {
  id: number;
  title: string;
  original_url: string;
  published_at: string | null;
  source: { slug: string; name: string };
  tags: Tag[];
};

export type ArticlePage = { items: Article[]; page: number; has_next: boolean };

const publicationDate = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

export function ArticleList({ articles, action }: { articles: Article[]; action?: (article: Article) => ReactNode }) {
  if (!articles.length) return null;
  return (
    <ul className="divide-y divide-slate-200 rounded-xl border border-slate-300 bg-white">
      {articles.map((article) => (
        <li key={article.id} className="p-4 sm:p-5">
          <article className="space-y-2">
            <h3 className="wrap-break-word text-base font-semibold sm:text-lg">
              <a className="underline decoration-slate-400 underline-offset-3" href={`/articles/${article.id}`}>{article.title}</a>
            </h3>
            <p className="text-sm text-slate-700">
              {article.source.name}
              {article.published_at && <> · <time dateTime={article.published_at}>
                {publicationDate.format(new Date(article.published_at))}
              </time></>}
            </p>
            {article.tags.length > 0 && <ul aria-label="Article tags" className="flex flex-wrap gap-1.5">
              {article.tags.map((tag) => <li className="rounded-md bg-slate-100 px-2 py-1 text-sm" key={tag.id}>{tag.name}</li>)}
            </ul>}
            {action?.(article)}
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
      <button className="rounded border px-3 py-2 disabled:opacity-50" disabled={page === 1} onClick={() => onChange(page - 1)}>
        Previous
      </button>
      <span>Page {page}</span>
      <button className="rounded border px-3 py-2 disabled:opacity-50" disabled={!hasNext} onClick={() => onChange(page + 1)}>
        Next
      </button>
    </nav>
  );
}

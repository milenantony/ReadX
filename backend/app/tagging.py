import re

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .models import ArticleTag, Tag

TOPICS = {
    "ai": ("AI news & incidents", ("ai", "artificial intelligence", "large language model", "llm", "chatgpt", "openai", "anthropic", "claude", "gemini", "copilot", "codex")),
    "incidents": ("IT outages & security", ("outage", "outages", "incident", "breach", "cyberattack", "ransomware", "vulnerability", "zero day", "service disruption")),
    "emerging-tech": ("Emerging tech & stacks", ("releases", "released", "release candidate", "general availability", "framework", "open source", "language", "developer preview")),
    "company": ("Company news", ("acquires", "acquisition", "funding", "raises", "merger", "ipo", "ceo", "partnership", "earnings")),
    "workforce": ("Hiring & layoffs", ("hiring", "hires", "rehires", "layoff", "layoffs", "lay off", "laid off", "job cuts", "cuts jobs", "job openings", "workforce reduction", "cuts staff")),
    "community": ("Professional community", ()),
}

TECHNOLOGIES = {
    "python": ("Python", ("python", "cpython")),
    "javascript": ("JavaScript", ("javascript", "js")),
    "typescript": ("TypeScript", ("typescript",)),
    "react": ("React", ("react", "react native", "next.js")),
    "vue": ("Vue", ("vue", "vue.js", "nuxt")),
    "fastapi": ("FastAPI", ("fastapi",)),
    "postgresql": ("PostgreSQL", ("postgresql", "postgres", "psycopg")),
    "docker": ("Docker", ("docker", "docker compose")),
    "kubernetes": ("Kubernetes", ("kubernetes", "k8s", "kubectl")),
    "aws": ("AWS", ("aws", "amazon web services", "ec2", "amazon s3")),
    "azure": ("Azure", ("azure",)),
    "cloudflare": ("Cloudflare", ("cloudflare",)),
    "rust": ("Rust", ("rust", "rustlang")),
    "go": ("Go", ("golang", "go compiler", "go 1")),
    "openai": ("OpenAI", ("openai", "chatgpt", "codex", "gpt")),
    "claude": ("Claude", ("claude", "anthropic")),
    "gemini": ("Gemini", ("gemini",)),
}

SOURCE_TOPICS = {
    "cloudflare-status": ("incidents",),
    "openai-status": ("ai", "incidents"),
    "claude-status": ("ai", "incidents"),
    "cisa": ("incidents",),
    "techcrunch-layoffs": ("workforce",),
    "techcrunch-hiring": ("workforce",),
    "microsoft": ("company",),
    "apple": ("company",),
    "linkedin": ("community",),
}
SOURCE_TECHNOLOGIES = {
    "cloudflare": ("cloudflare",), "cloudflare-status": ("cloudflare",),
    "openai-status": ("openai",), "claude-status": ("claude",),
    "aws": ("aws",), "python": ("python",), "vue": ("vue",),
    "kubernetes": ("kubernetes",), "rust": ("rust",), "go": ("go",),
}
CATALOGS = {"topic": TOPICS, "technology": TECHNOLOGIES}

def compile_aliases(aliases: tuple[str, ...]):
    if not aliases:
        return None
    alternatives = "|".join(re.escape(alias) for alias in aliases)
    return re.compile(rf"(?<!\w)(?:{alternatives})(?!\w)", re.IGNORECASE)

RULES = {
    (kind, slug): compile_aliases(aliases)
    for kind, catalog in CATALOGS.items()
    for slug, (_, aliases) in catalog.items()
}

def classify(title: str, source: str) -> set[tuple[str, str]]:
    tags = {key for key, pattern in RULES.items() if pattern and pattern.search(title)}
    tags.update(("topic", slug) for slug in SOURCE_TOPICS.get(source, ()))
    tags.update(("technology", slug) for slug in SOURCE_TECHNOLOGIES.get(source, ()))
    return tags

def seed_tags(db: Session) -> None:
    rows = [
        {"kind": kind, "slug": slug, "name": name}
        for kind, catalog in CATALOGS.items()
        for slug, (name, _) in catalog.items()
    ]
    db.execute(insert(Tag).values(rows).on_conflict_do_nothing(index_elements=["kind", "slug"]))

def tag_ids(db: Session) -> dict[tuple[str, str], int]:
    return {(kind, slug): tag_id for kind, slug, tag_id in db.execute(select(Tag.kind, Tag.slug, Tag.id))}

def add_article_tags(db: Session, articles, ids: dict[tuple[str, str], int], *, replace: bool = False) -> None:
    articles = list(articles)
    if not articles:
        return
    if replace:
        db.execute(delete(ArticleTag).where(ArticleTag.article_id.in_([row[0] for row in articles])))
    rows = [
        {"article_id": article_id, "tag_id": ids[key]}
        for article_id, title, source in articles
        for key in classify(title, source)
        if key in ids
    ]
    if rows:
        db.execute(insert(ArticleTag).on_conflict_do_nothing(), rows)

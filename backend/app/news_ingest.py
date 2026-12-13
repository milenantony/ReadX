import logging
from calendar import timegm
from datetime import datetime, timezone
from urllib.parse import unquote_plus, urljoin, urlsplit, urlunsplit

import feedparser
import httpx
from sqlalchemy import bindparam, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .db import engine
from .enrichment import LICENSED_INPUTS
from .feed_text import INCIDENT_HOSTS, publisher_feed_content
from .models import Article, NewsSource
from .tagging import add_article_tags, seed_tags, tag_ids

log = logging.getLogger(__name__)
MAX_FEED_BYTES = 4 * 1024 * 1024
TRACKING_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid"}
IMPORT_LOCK = 73409114

DEFAULT_SOURCES = (
    ("ars", "Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
    ("github", "GitHub Blog", "https://github.blog/feed/"),
    ("cloudflare", "Cloudflare Blog", "https://blog.cloudflare.com/rss/"),
    ("aws", "AWS News Blog", "https://aws.amazon.com/blogs/aws/feed/"),
    ("google-security", "Google Online Security Blog", "https://security.googleblog.com/feeds/posts/default"),
    ("python", "Python Insider", "https://blog.python.org/feeds/posts/default"),
    ("mdn", "MDN Blog", "https://developer.mozilla.org/en-US/blog/rss.xml"),
    ("vue", "Vue.js Blog", "https://blog.vuejs.org/feed.rss"),
    ("kubernetes", "Kubernetes Blog", "https://kubernetes.io/feed.xml"),
    ("rust", "Rust Blog", "https://blog.rust-lang.org/feed.xml"),
    ("go", "The Go Blog", "https://go.dev/blog/feed.atom"),
    ("stackoverflow", "Stack Overflow Blog", "https://stackoverflow.blog/feed/"),
    ("cloudflare-status", "Cloudflare Status", "https://www.cloudflarestatus.com/api/v3/incidents.rss"),
    ("openai-status", "OpenAI Status", "https://status.openai.com/history.rss"),
    ("claude-status", "Claude Status", "https://status.claude.com/history.rss"),
    ("cisa", "CISA Cybersecurity Advisories", "https://www.cisa.gov/cybersecurity-advisories/all.xml"),
    ("techcrunch-layoffs", "TechCrunch · Layoffs", "https://techcrunch.com/tag/layoffs/feed/"),
    ("techcrunch-hiring", "TechCrunch · Hiring", "https://techcrunch.com/tag/hiring/feed/"),
    ("microsoft", "Microsoft Official Blog", "https://blogs.microsoft.com/feed/"),
    ("apple", "Apple Newsroom", "https://www.apple.com/newsroom/rss-feed.rss"),
)

def seed_sources() -> None:
    rows = [{"slug": slug, "name": name, "feed_url": url} for slug, name, url in DEFAULT_SOURCES]
    with Session(engine) as db, db.begin():
        db.execute(insert(NewsSource).values(rows).on_conflict_do_nothing(index_elements=["slug"]))
        seed_tags(db)

def backfill_tags() -> int:
    with Session(engine) as db, db.begin():
        db.execute(text("select pg_advisory_xact_lock(:key)"), {"key": IMPORT_LOCK})
        seed_tags(db)
        ids = tag_ids(db)
        articles = select(Article.id, Article.title, NewsSource.slug).join(NewsSource)
        count = 0
        for batch in db.execute(articles.execution_options(yield_per=500)).partitions():
            add_article_tags(db, batch, ids, replace=True)
            count += len(batch)
        return count

def add_linkedin_story(link: str, title: str, author: str) -> bool:
    urls = article_urls(link, "https://www.linkedin.com/")
    if urls is None:
        raise ValueError("Enter a valid LinkedIn post or article URL")
    original, canonical = urls
    parts = urlsplit(canonical)
    if (
        parts.scheme != "https" or parts.netloc not in {"www.linkedin.com", "linkedin.com"}
        or not parts.path.startswith(("/posts/", "/pulse/", "/feed/update/urn:li:activity:"))
    ):
        raise ValueError("Enter an HTTPS LinkedIn post or article URL")
    label = " ".join(f"{author.strip()}: {title.strip()}".split())
    if not title.strip() or not author.strip() or len(label) > 500:
        raise ValueError("Enter the author and title, up to 500 characters combined")
    canonical = urlunsplit(("https", "www.linkedin.com", parts.path.rstrip("/"), "", ""))
    with Session(engine) as db, db.begin():
        db.execute(
            insert(NewsSource).values(slug="linkedin", name="LinkedIn", feed_url=None)
            .on_conflict_do_nothing(index_elements=["slug"])
        )
        source_id = db.scalar(select(NewsSource.id).where(NewsSource.slug == "linkedin"))
        statement = insert(Article).values(
            source_id=source_id, title=label, original_url=original, canonical_url=canonical,
            published_at=None,
        ).on_conflict_do_nothing(index_elements=["canonical_url"]).returning(Article.id)
        article_id = db.scalar(statement)
        if article_id is None:
            return False
        seed_tags(db)
        add_article_tags(db, [(article_id, label, "linkedin")], tag_ids(db))
        return True

def article_urls(link: str, base_url: str) -> tuple[str, str] | None:
    try:
        original = urljoin(base_url, link.strip())
        parts = urlsplit(original)
        hostname = parts.hostname
        port = parts.port
    except ValueError:
        return None
    if (
        len(original) > 2048 or parts.scheme not in {"https", "http"} or not hostname
        or parts.username is not None or parts.password is not None
        or any(character.isspace() or ord(character) < 32 or character == "\\" for character in original)
    ):
        return None
    authority = f"[{hostname}]" if ":" in hostname else hostname
    if port is not None and (parts.scheme, port) not in {("https", 443), ("http", 80)}:
        authority += f":{port}"
    query = "&".join(
        item for item in parts.query.split("&")
        if not (key := unquote_plus(item.partition("=")[0]).lower()).startswith("utm_")
        and key not in TRACKING_KEYS
    )
    canonical = urlunsplit((parts.scheme, authority, parts.path or "/", query, ""))
    if len(canonical.encode("utf-8")) > 2048:
        return None
    return original, canonical

def fetch_feed(client: httpx.Client, url: str):
    for attempt in range(2):
        try:
            with client.stream("GET", url) as response:
                response.raise_for_status()
                content = bytearray()
                for chunk in response.iter_bytes():
                    content.extend(chunk)
                    if len(content) > MAX_FEED_BYTES:
                        raise ValueError("Feed exceeds 4 MiB")
                return feedparser.parse(bytes(content)), str(response.url)
        except httpx.TransportError:
            if attempt == 1:
                raise
        except httpx.HTTPStatusError as error:
            if attempt == 1 or error.response.status_code < 500:
                raise

def article_row(entry, source: NewsSource, base_url: str) -> dict | None:
    title = " ".join(str(entry.get("title") or "").split())[:500]
    link = entry.get("link")
    urls = article_urls(link, base_url) if isinstance(link, str) and link.strip() else None
    if not title or urls is None:
        return None
    original, canonical = urls
    parsed_date = entry.get("published_parsed") or entry.get("updated_parsed")
    try:
        published_at = datetime.fromtimestamp(timegm(parsed_date), timezone.utc) if parsed_date else None
    except (ValueError, OverflowError, OSError):
        published_at = None
    feed_text, feed_assets = publisher_feed_content(entry, source.slug, original)
    return {
        "source_id": source.id, "title": title, "original_url": original,
        "canonical_url": canonical, "published_at": published_at,
        "feed_text": feed_text, "feed_assets": feed_assets,
    }

def import_source(client: httpx.Client, source: NewsSource) -> int:
    feed, base_url = fetch_feed(client, source.feed_url)
    if not feed.version or (feed.bozo and not feed.entries):
        raise ValueError("Response is not a readable RSS or Atom feed")
    rows = [
        row for entry in feed.entries
        if (row := article_row(entry, source, base_url)) is not None
    ]
    with Session(engine) as db, db.begin():
        inserted = 0
        if rows:
            statement = insert(Article).on_conflict_do_nothing(index_elements=["canonical_url"]).returning(
                Article.id, Article.title
            )
            articles = db.execute(statement, rows).all()
            add_article_tags(db, [(article_id, title, source.slug) for article_id, title in articles], tag_ids(db))
            inserted = len(articles)
            available = [
                {"article_url": row["canonical_url"], "article_text": row["feed_text"]}
                for row in rows if row["feed_text"] is not None
            ]
            if available:
                article_table = Article.__table__
                db.connection().execute(
                    update(article_table).where(
                        article_table.c.source_id == source.id,
                        article_table.c.canonical_url == bindparam("article_url"),
                        article_table.c.feed_text.is_distinct_from(bindparam("article_text"))
                        if source.slug in (INCIDENT_HOSTS.keys() | LICENSED_INPUTS)
                        else article_table.c.feed_text.is_(None),
                    ).values(feed_text=bindparam("article_text")),
                    available,
                )
            available_assets = [
                {"article_url": row["canonical_url"], "article_assets": row["feed_assets"]}
                for row in rows if row["feed_assets"] is not None
            ]
            if available_assets:
                article_table = Article.__table__
                db.connection().execute(
                    update(article_table).where(
                        article_table.c.source_id == source.id,
                        article_table.c.canonical_url == bindparam("article_url"),
                        article_table.c.feed_assets.is_(None),
                    ).values(feed_assets=bindparam("article_assets")),
                    available_assets,
                )
        stored_source = db.get(NewsSource, source.id)
        stored_source.last_success_at = datetime.now(timezone.utc)
    return inserted

def run_import(slug: str | None = None, transport: httpx.BaseTransport | None = None) -> dict[str, int | None]:
    with engine.begin() as lock:
        if not lock.scalar(text("select pg_try_advisory_xact_lock(:key)"), {"key": IMPORT_LOCK}):
            log.info("RSS import skipped because another run is active")
            return {}
        with Session(engine) as db:
            query = select(NewsSource).where(
                NewsSource.enabled, NewsSource.feed_url.is_not(None), NewsSource.feed_url != ""
            ).order_by(NewsSource.slug)
            if slug is not None:
                query = query.where(NewsSource.slug == slug)
            sources = list(db.scalars(query))
        if slug is not None and not sources:
            raise ValueError(f"Unknown or disabled source: {slug}")
        results: dict[str, int | None] = {}
        with httpx.Client(
            transport=transport, follow_redirects=True, max_redirects=4,
            timeout=10.0, headers={"User-Agent": "ReadX/0.2 (RSS reader)"},
        ) as client:
            for source in sources:
                try:
                    results[source.slug] = import_source(client, source)
                    log.info("RSS source %s imported %s new articles", source.slug, results[source.slug])
                except (httpx.HTTPError, ValueError) as error:
                    results[source.slug] = None
                    log.warning("RSS source %s failed: %s", source.slug, error)
        return results

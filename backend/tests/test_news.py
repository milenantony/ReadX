from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from app.db import engine
from app.feed_text import FEED_TEXT_HOSTS, publisher_feed_content
from app.main import app
from app.models import NewsSource
from app.news_ingest import article_urls, run_import

def test_normalizes_article_urls_without_losing_content_parameters():
    original, canonical = article_urls(
        "https://EXAMPLE.com:443/story?id=123&utm_campaign=test#summary", "https://example.com/feed"
    )
    assert original.endswith("#summary")
    assert canonical == "https://example.com/story?id=123"
    assert article_urls("javascript:alert(1)", "https://example.com/feed") is None
    assert article_urls("https://user@example.com/story", "https://example.com/feed") is None

def test_import_is_repeatable_and_handles_failing_sources(monkeypatch):
    marker = uuid4().hex
    good_slug, bad_slug, invalid_slug = (f"{prefix}-{marker}" for prefix in ("good", "bad", "xml"))
    url = f"https://example.com/{marker}"
    monkeypatch.setitem(FEED_TEXT_HOSTS, good_slug, "example.com")
    feed = f"""<rss version="2.0"><channel><title>Publisher</title><link>{url}</link>
    <description>Technology news</description>
    <item><title>Newest</title><link>{url}/new?utm_medium=rss</link>
    <description><![CDATA[<p>First paragraph.</p><p>Second &amp; final paragraph.</p>]]></description>
    <pubDate>Thu, 03 Dec 2026 12:00:00 GMT</pubDate></item>
    <item><title>Duplicate</title><link>{url}/new</link></item>
    <item><title>Oldest</title><link>{url}/old</link>
    <pubDate>Wed, 02 Dec 2026 12:00:00 GMT</pubDate></item>
    <item><title>Undated</title><link>{url}/undated</link></item>
    <item><title>Missing link</title></item>
    </channel></rss>"""
    empty_feed = "<rss version='2.0'><channel><title>Empty</title></channel></rss>"
    timeouts = 0

    def respond(request):
        nonlocal timeouts
        if request.url.path == "/bad":
            timeouts += 1
            raise httpx.ReadTimeout("test timeout", request=request)
        if request.url.path == "/broken":
            return httpx.Response(200, text="<html>not a feed</html>")
        return httpx.Response(200, text=feed if request.url.path == f"/{marker}" else empty_feed)

    transport = httpx.MockTransport(respond)
    slugs = (good_slug, bad_slug, invalid_slug)
    with Session(engine) as db, db.begin():
        db.add_all([
            NewsSource(slug=good_slug, name="Fixture Publisher", feed_url=url),
            NewsSource(slug=bad_slug, name="Timeout Publisher", feed_url="https://example.com/bad"),
            NewsSource(slug=invalid_slug, name="Broken Publisher", feed_url="https://example.com/broken"),
        ])
    try:
        results = run_import(transport=transport)
        assert results[bad_slug] is None and timeouts == 2
        assert results[invalid_slug] is None
        assert results[good_slug] == 3
        assert run_import(good_slug, transport=transport) == {good_slug: 0}
        with engine.begin() as lock:
            lock.execute(text("select pg_advisory_xact_lock(73409114)"))
            assert run_import(good_slug, transport=transport) == {}

        with TestClient(app) as client:
            sources = client.get("/api/sources").json()
            assert {"slug": good_slug, "name": "Fixture Publisher"} in sources
            params = {"source": good_slug, "page_size": 2}
            first = client.get("/api/articles", params=params).json()
            assert [item["title"] for item in first["items"]] == ["Newest", "Oldest"]
            assert first["items"][0]["original_url"] == f"{url}/new?utm_medium=rss"
            assert first["items"][0]["source"]["slug"] == good_slug
            article_id = first["items"][0]["id"]
            detail = client.get(f"/api/articles/{article_id}")
            assert detail.status_code == 200
            assert detail.json()["feed_text"] == "First paragraph.\n\nSecond & final paragraph."
            assert detail.json()["original_url"] == first["items"][0]["original_url"]
            assert client.get("/api/articles/0").status_code == 404
            assert first["has_next"] is True
            second = client.get("/api/articles", params={**params, "page": 2}).json()
            assert [item["title"] for item in second["items"]] == ["Undated"]
            assert second["has_next"] is False
            oldest = client.get("/api/articles", params={**params, "sort": "oldest"}).json()
            assert oldest["items"][0]["title"] == "Oldest"
            assert client.get("/api/articles", params={"page": 0}).status_code == 422
    finally:
        with Session(engine) as db, db.begin():
            db.execute(delete(NewsSource).where(NewsSource.slug.in_(slugs)))

def test_reader_content_preserves_code_and_uses_incident_facts():
    release = {"content": [{
        "type": "text/html",
        "value": "<h2>What changed</h2><p>Two\n lines of prose.</p><pre>first\n  second</pre>",
    }]}
    text, _ = publisher_feed_content(release, "rust", "https://blog.rust-lang.org/release/")
    assert text == "## What changed\n\nTwo lines of prose.\n\n```\nfirst\n  second\n```"
    feed = {"summary": "<p><small>Dec 9, 14:12 UTC</small><br><strong>Resolved</strong> - Narrative.</p>"}
    text, _ = publisher_feed_content(feed, "cloudflare-status", "https://www.cloudflarestatus.com/incidents/example")
    assert text == "Dec 9, 14:12 UTC — Resolved"
    assert publisher_feed_content(feed, "cloudflare-status", "https://example.com/") == (None, None)
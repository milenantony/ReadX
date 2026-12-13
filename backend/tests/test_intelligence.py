from datetime import datetime, time, timedelta, timezone
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app import enrichment
from app.db import engine
from app.enrichment import GeminiProvider, enrich_articles
from app.main import app
from app.models import Article, ArticleEnrichment, ArticleTag, NewsSource, Tag, TrendSnapshot
from app.trends import rebuild_trends, utc_today
from sqlalchemy.orm import Session

def test_enrichment_caches_and_retries(monkeypatch):
    key = uuid4().hex
    slug = f"e-{key}"
    monkeypatch.setattr(enrichment, "LICENSED_INPUTS", {slug})
    link = f"https://example.com/{key}"
    with Session(engine) as db, db.begin():
        source = NewsSource(slug=slug, name="Licensed fixture")
        db.add(source)
        db.flush()
        article = Article(
            source_id=source.id, title="Fixture", original_url=link, canonical_url=link,
            published_at=datetime.now(timezone.utc),
            feed_text="The release adds a new way to manage deployments. " * 6,
        )
        db.add(article)
        db.flush()
        article_id = article.id

    calls = 0

    def respond(request):
        nonlocal calls
        calls += 1
        assert request.headers["x-goog-api-key"] == "test-key"
        assert "responseJsonSchema" in request.content.decode()
        if calls == 1:
            return httpx.Response(429)
        if calls == 2:
            return httpx.Response(503)
        return httpx.Response(200, json={"candidates": [{"finishReason": "STOP", "content": {"parts": [{
            "text": '{"summary":"The release changes how deployments are managed.",'
            '"explanation":"The new deployment workflow is described in the release.",'
            '"topics":["emerging-tech","unknown"],"technologies":["kubernetes"]}'
        }]}}]})

    try:
        assert enrich_articles()["extractive"] == 1
        assert enrich_articles()["extractive"] == 0
        with httpx.Client(transport=httpx.MockTransport(respond)) as http, TestClient(app) as browser:
            provider = GeminiProvider(http, "test-model", "test-key")
            assert enrich_articles(provider)["failed"] == 1
            assert browser.get(f"/api/articles/{article_id}").json()["enrichment"]["provider"] == "extractive"
            assert enrich_articles(provider)["failed"] == 0 and calls == 1
            with Session(engine) as db, db.begin():
                db.get(ArticleEnrichment, article_id).next_attempt_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            assert enrich_articles(provider)["gemini"] == 1
            assert enrich_articles(provider)["gemini"] == 0 and calls == 3
            saved = browser.get(f"/api/articles/{article_id}").json()["enrichment"]
            assert saved["provider"] == "gemini"
            assert saved["technologies"] == ["Kubernetes"]
            assert saved["topics"] == ["Emerging tech & stacks"]
            assert saved["explanation"]
    finally:
        with Session(engine) as db, db.begin():
            db.execute(delete(NewsSource).where(NewsSource.slug == slug))

def test_weekly_trends_and_history_count_distinct_daily_publishers():
    key = uuid4().hex
    slug = f"t-{key}"
    end = utc_today() - timedelta(days=1)
    start = end - timedelta(days=13)
    with Session(engine) as db, db.begin():
        tag = Tag(kind="technology", slug=slug, name="Fixture Trend")
        first = NewsSource(slug=f"a-{key}", name="Publisher A")
        second = NewsSource(slug=f"b-{key}", name="Publisher B")
        hidden = NewsSource(slug=f"c-{key}", name="Publisher C", enabled=False)
        db.add_all([tag, first, second, hidden])
        db.flush()
        for index, (day, publisher) in enumerate(((end, first), (end, first), (end, second), (start, first), (end, hidden))):
            url = f"https://example.com/{key}/{index}"
            article = Article(
                source_id=publisher.id, title="Fixture", original_url=url, canonical_url=url,
                published_at=datetime.combine(day, time(23, 59), timezone.utc),
            )
            db.add(article)
            db.flush()
            db.add(ArticleTag(article_id=article.id, tag_id=tag.id))
    try:
        rebuild_trends(start, end)
        rebuild_trends(start, end)
        with Session(engine) as db:
            tag_id = db.scalar(select(Tag.id).where(Tag.slug == slug))
            snapshot = db.get(TrendSnapshot, (tag_id, end))
            assert (snapshot.articles, snapshot.sources) == (3, 2)
        with TestClient(app) as client:
            report = client.get("/api/trends", params={"days": 7, "limit": 50}).json()
            item = next(item for item in report["items"] if item["slug"] == slug)
            assert (item["attention_score"], item["previous_articles"], item["growth_percent"]) == (8, 1, 200)
            assert item["direction"] == "rising"
            history = client.get(f"/api/trends/{slug}", params={"days": 7}).json()["days"]
            assert len(history) == 7 and history[-1]["publishers"] == 2 and history[0]["articles"] == 0
            assert client.get("/api/trends", params={"days": 8}).status_code == 422
    finally:
        with Session(engine) as db, db.begin():
            db.execute(delete(Tag).where(Tag.slug == slug))
            db.execute(delete(NewsSource).where(NewsSource.slug.in_([f"{prefix}-{key}" for prefix in ("a", "b", "c")])))

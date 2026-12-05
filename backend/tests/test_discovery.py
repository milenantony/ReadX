from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db import engine
from app.main import app
from app.models import NewsSource, User
from app.news_ingest import add_linkedin_story, backfill_tags, run_import
from app.tagging import classify

def test_classification_matches_aliases_and_multiple_topics():
    assert classify("K8s outage interrupts OpenAI workloads", "test") >= {
        ("technology", "kubernetes"), ("technology", "openai"),
        ("topic", "ai"), ("topic", "incidents"),
    }
    assert ("topic", "ai") not in classify("Email delivery slowed", "test")
    assert ("topic", "workforce") in classify("Update from leadership", "techcrunch-layoffs")

def test_discovery_and_preferences():
    key = uuid4().hex
    slug = f"t-{key}"
    base = f"https://example.com/{key}"
    emails = [f"{prefix}-{key}@example.com" for prefix in ("first", "second")]
    with Session(engine) as db, db.begin():
        db.add(NewsSource(slug=slug, name="Discovery Publisher", feed_url=base))
    rss = "".join(
        f"<item><title>{title}</title><link>{base}/{path}</link>"
        "<pubDate>Thu, 01 Jan 2099 00:00:00 GMT</pubDate></item>"
        for path, title in (("both", "Python releases AI tool"), ("one", "Python update"), ("neither", "A company hires developers"))
    )
    transport = httpx.MockTransport(lambda _: httpx.Response(
        200, text=f'<rss version="2.0"><channel><title>Fixture</title>{rss}</channel></rss>'
    ))
    try:
        assert backfill_tags() >= 0
        assert run_import(slug, transport=transport) == {slug: 3}
        with TestClient(app) as reader, TestClient(app) as second:
            tags = {(row["kind"], row["slug"]): row["id"] for row in reader.get("/api/tags").json()}
            assert reader.get("/api/me/preferences").status_code == 401
            assert reader.get("/api/me/feed").status_code == 401
            filtered = reader.get("/api/articles", params={"source": slug, "topic": "ai", "technology": "python"}).json()
            assert [row["title"] for row in filtered["items"]] == ["Python releases AI tool"]
            for client, email in zip((reader, second), emails):
                credentials = {"email": email, "password": "ReadX-discovery-test"}
                assert client.post("/api/auth/register", json=credentials).status_code == 201
                assert client.post("/api/auth/login", json=credentials).status_code == 200
            assert reader.get("/api/me/feed").json()["items"] == []
            chosen = [tags["topic", "ai"], tags["technology", "python"]]
            assert reader.put("/api/me/preferences", json={"tag_ids": chosen}).status_code == 200
            assert reader.put("/api/me/preferences", json={"tag_ids": [-1]}).status_code == 422
            assert set(reader.get("/api/me/preferences").json()["tag_ids"]) == set(chosen)
            assert second.get("/api/me/preferences").json() == {"tag_ids": []}
            personal = reader.get("/api/me/feed", params={"page_size": 100}).json()["items"]
            fixture = [article["title"] for article in personal if article["source"]["slug"] == slug]
            assert fixture == ["Python releases AI tool", "Python update"]
            assert reader.put("/api/me/preferences", json={"tag_ids": []}).status_code == 200
            assert reader.get("/api/me/feed").json()["items"] == []
    finally:
        with Session(engine) as db, db.begin():
            db.execute(delete(User).where(User.email.in_(emails)))
            db.execute(delete(NewsSource).where(NewsSource.slug == slug))

def test_attributed_linkedin_links_are_deduplicated():
    from app.models import Article
    url = f"https://www.linkedin.com/posts/{uuid4().hex}"
    try:
        assert add_linkedin_story(f"{url}?trk=test", "Python release", "Example Author")
        assert not add_linkedin_story(url, "Python release", "Example Author")
        with TestClient(app) as client:
            articles = client.get("/api/articles", params={"source": "linkedin", "topic": "community"}).json()["items"]
        assert any(row["title"] == "Example Author: Python release" and row["original_url"].startswith(url) for row in articles)
    finally:
        with Session(engine) as db, db.begin():
            db.execute(delete(Article).where(Article.canonical_url == url))

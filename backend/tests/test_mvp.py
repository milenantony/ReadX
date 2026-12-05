from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db import engine
from app.main import app
from app.models import Article, ArticleTag, NewsSource, Tag, User

def test_search_and_private_bookmarks():
    key = uuid4().hex
    slug = f"mvp-{key}"
    emails = [f"{prefix}-{key}@example.com" for prefix in ("one", "two")]
    with Session(engine) as db, db.begin():
        source = NewsSource(slug=slug, name="Search Fixture")
        tag = Tag(slug=slug, name="WidgetOps", kind="technology")
        db.add_all([source, tag])
        db.flush()
        db.add_all([
            Article(source_id=source.id, title="Release hit 25%", original_url=f"https://example.com/{key}/one",
                    canonical_url=f"https://example.com/{key}/one"),
            Article(source_id=source.id, title="Another release", original_url=f"https://example.com/{key}/two",
                    canonical_url=f"https://example.com/{key}/two"),
        ])
        db.flush()
        first = db.query(Article).filter_by(canonical_url=f"https://example.com/{key}/one").one()
        article_id = first.id
        db.add(ArticleTag(article_id=article_id, tag_id=tag.id))
    try:
        with TestClient(app) as reader, TestClient(app) as other:
            result = reader.get("/api/articles", params={"q": "  FIXTURE   widgetops 25%  ", "source": slug}).json()
            assert [item["id"] for item in result["items"]] == [article_id]
            assert reader.get("/api/articles", params={"q": "%", "source": slug}).json()["items"][0]["id"] == article_id
            assert not reader.get("/api/articles", params={"q": "unmatched", "source": slug}).json()["items"]
            endpoint = f"/api/me/bookmarks/{article_id}"
            assert reader.put(endpoint).status_code == 401
            for client, email in zip((reader, other), emails):
                credentials = {"email": email, "password": "ReadX-bookmark-test"}
                assert client.post("/api/auth/register", json=credentials).status_code == 201
                assert client.post("/api/auth/login", json=credentials).status_code == 200
            assert reader.put("/api/me/bookmarks/0").status_code == 404
            assert reader.put(endpoint).status_code == 204
            assert reader.put(endpoint).status_code == 204
            assert reader.get(endpoint).json() == {"saved": True}
            assert other.get(endpoint).json() == {"saved": False}
            assert other.delete(endpoint).status_code == 204
            assert not other.get("/api/me/bookmarks").json()["items"]
            listing = reader.get("/api/me/bookmarks")
            assert listing.headers["cache-control"] == "private, no-store"
            assert [item["id"] for item in listing.json()["items"]] == [article_id]
            assert reader.delete(endpoint).status_code == 204
            assert reader.delete(endpoint).status_code == 204
            assert not reader.get("/api/me/bookmarks").json()["items"]
    finally:
        with Session(engine) as db, db.begin():
            db.execute(delete(User).where(User.email.in_(emails)))
            db.execute(delete(Tag).where(Tag.slug == slug))
            db.execute(delete(NewsSource).where(NewsSource.slug == slug))

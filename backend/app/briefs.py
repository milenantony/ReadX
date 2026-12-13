import json
from pathlib import Path

from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .db import engine
from .models import Article, NewsSource
from .news_ingest import IMPORT_LOCK, article_urls
from .tagging import add_article_tags, seed_tags, tag_ids


class Reference(BaseModel):
    url: str
    label: str = Field(min_length=1, max_length=200)


class Brief(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    published_at: AwareDatetime
    source_url: str
    text: str = Field(min_length=80, max_length=12000)
    references: list[Reference] = Field(default_factory=list, max_length=8)


def publish_briefs(path: Path) -> int:
    briefs = [Brief.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))]
    records = []
    for brief in briefs:
        urls = article_urls(brief.source_url, "")
        if not urls or not urls[0].startswith("https://"):
            raise ValueError("Briefs require an absolute HTTPS primary source URL")
        if len(brief.text.strip()) < 80 or not brief.title.strip():
            raise ValueError("Briefs require a title and a readable article body")
        for reference in brief.references:
            if not reference.url.startswith("https://") or not article_urls(reference.url, ""):
                raise ValueError("Brief references require absolute HTTPS URLs")
        records.append((brief, urls))
    with Session(engine) as db, db.begin():
        db.execute(text("select pg_advisory_xact_lock(:key)"), {"key": IMPORT_LOCK})
        seed_tags(db)
        db.execute(insert(NewsSource).values(slug="readx-briefs", name="ReadX Briefs")
                   .on_conflict_do_nothing(index_elements=["slug"]))
        source_id = db.scalar(select(NewsSource.id).where(NewsSource.slug == "readx-briefs"))
        written = []
        for brief, (original, canonical) in records:
            row = insert(Article).values(
                source_id=source_id, title=brief.title.strip(), published_at=brief.published_at,
                original_url=original, canonical_url=canonical, feed_text=brief.text.strip(),
                feed_assets={"images": [], "links": [ref.model_dump() for ref in brief.references]},
            )
            article_id = db.scalar(row.on_conflict_do_update(
                index_elements=["canonical_url"], where=Article.source_id == source_id,
                set_={field: getattr(row.excluded, field) for field in
                      ("title", "published_at", "original_url", "feed_text", "feed_assets")},
            ).returning(Article.id))
            if article_id is not None:
                written.append((article_id, brief.title, "readx-briefs"))
        add_article_tags(db, written, tag_ids(db), replace=True)
    return len(written)

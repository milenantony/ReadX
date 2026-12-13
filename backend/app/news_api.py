from datetime import datetime
from textwrap import shorten
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, insert, literal, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import defer

from .models import Article, ArticleTag, Bookmark, NewsSource, Tag, User, UserTag
from .db import settings
from .enrichment import LICENSED_INPUTS, EnrichmentView, article_enrichment, run_enrichment
from .protection import rate_limit_auth
from .sessions import Db, SignedInUser

router = APIRouter(prefix="/api", tags=["news"])
Slug = Annotated[str | None, Query(max_length=40)]
Page = Annotated[int, Query(ge=1, le=10000)]
PageSize = Annotated[int, Query(ge=1, le=100)]

class SourceView(BaseModel):
    slug: str
    name: str

class TagView(BaseModel):
    id: int
    kind: Literal["topic", "technology"]
    slug: str
    name: str

class Preferences(BaseModel):
    tag_ids: set[int] = Field(max_length=100)

class ArticleView(BaseModel):
    id: int
    title: str
    original_url: str
    published_at: datetime | None
    source: SourceView
    tags: list[TagView]
    preview: str | None = None

class ArticlePage(BaseModel):
    items: list[ArticleView]
    page: int
    has_next: bool

class ArticleImage(BaseModel):
    url: str
    alt: str

class ArticleLink(BaseModel):
    url: str
    label: str

class ArticleAssets(BaseModel):
    images: list[ArticleImage]
    links: list[ArticleLink]

class ArticleDetail(ArticleView):
    feed_text: str | None
    license_url: str | None
    feed_assets: ArticleAssets | None
    enrichment: EnrichmentView | None
    summary_eligible: bool

class BookmarkStatus(BaseModel):
    saved: bool

@router.get("/sources", response_model=list[SourceView])
def list_sources(db: Db, readable: bool = False):
    query = select(NewsSource).where(NewsSource.enabled)
    if readable:
        query = query.where(select(Article.id).where(Article.source_id == NewsSource.id, readable_article()).exists())
    return db.scalars(query.order_by(NewsSource.name)).all()

@router.get("/tags", response_model=list[TagView])
def list_tags(db: Db):
    return db.scalars(select(Tag).order_by(Tag.kind, Tag.name)).all()

@router.get("/me/preferences", response_model=Preferences)
def get_preferences(db: Db, user: SignedInUser):
    ids = db.scalars(select(UserTag.tag_id).where(UserTag.user_id == user.id)).all()
    return Preferences(tag_ids=set(ids))

@router.put("/me/preferences", response_model=Preferences)
def save_preferences(preferences: Preferences, db: Db, user: SignedInUser):
    db.execute(select(User.id).where(User.id == user.id).with_for_update())
    ids = set(db.scalars(select(Tag.id).where(Tag.id.in_(preferences.tag_ids))))
    if ids != preferences.tag_ids:
        raise HTTPException(422, "One or more selected tags are unavailable")
    db.execute(delete(UserTag).where(UserTag.user_id == user.id))
    if ids:
        db.execute(insert(UserTag), [{"user_id": user.id, "tag_id": tag_id} for tag_id in ids])
    db.commit()
    return preferences

@router.get("/articles", response_model=ArticlePage)
def list_articles(
    db: Db,
    source: Slug = None,
    topic: Slug = None,
    technology: Slug = None,
    page: Page = 1,
    page_size: PageSize = 20,
    sort: Literal["newest", "oldest"] = "newest",
    readable: bool = False,
    q: Annotated[str | None, Query(max_length=120)] = None,
):
    order, tie_breaker = (
        (Article.published_at.desc(), Article.id.desc())
        if sort == "newest" else (Article.published_at.asc(), Article.id.asc())
    )
    query = public_articles(readable=readable)
    for term in (q or "").split():
        tag_matches = select(ArticleTag.article_id).join(Tag).where(
            ArticleTag.article_id == Article.id,
            or_(Tag.name.icontains(term, autoescape=True), Tag.slug.icontains(term, autoescape=True)),
        ).exists()
        query = query.where(or_(
            Article.title.icontains(term, autoescape=True),
            NewsSource.name.icontains(term, autoescape=True),
            tag_matches,
        ))
    if source is not None:
        query = query.where(NewsSource.slug == source)
    for kind, slug in (("topic", topic), ("technology", technology)):
        if slug is not None:
            match = select(ArticleTag.article_id).join(Tag).where(
                ArticleTag.article_id == Article.id, Tag.kind == kind, Tag.slug == slug
            ).exists()
            query = query.where(match)
    return article_page(db, query.order_by(order.nulls_last(), tie_breaker), page, page_size, preview=readable)

@router.get("/me/feed", response_model=ArticlePage)
def personalized_feed(db: Db, user: SignedInUser, page: Page = 1, page_size: PageSize = 20, readable: bool = False):
    matches = (
        select(ArticleTag.article_id, func.count().label("score"))
        .join(UserTag, UserTag.tag_id == ArticleTag.tag_id)
        .where(UserTag.user_id == user.id)
        .group_by(ArticleTag.article_id)
        .subquery()
    )
    query = public_articles(readable=readable).join(matches, matches.c.article_id == Article.id).order_by(
        matches.c.score.desc(), Article.published_at.desc().nulls_last(), Article.id.desc()
    )
    return article_page(db, query, page, page_size, preview=readable)

def readable_article():
    return func.length(func.btrim(Article.feed_text)) >= 80


def public_articles(*, readable: bool = False):
    query = select(Article, NewsSource).join(NewsSource).where(NewsSource.enabled)
    return query.where(readable_article()) if readable else query

@router.get("/me/bookmarks", response_model=ArticlePage)
def list_bookmarks(db: Db, user: SignedInUser, response: Response, page: Page = 1, page_size: PageSize = 20):
    response.headers["Cache-Control"] = "private, no-store"
    query = public_articles().join(Bookmark, Bookmark.article_id == Article.id).where(
        Bookmark.user_id == user.id,
    ).order_by(Bookmark.saved_at.desc(), Bookmark.article_id.desc())
    return article_page(db, query, page, page_size)

@router.get("/me/bookmarks/{article_id}", response_model=BookmarkStatus)
def bookmark_status(db: Db, user: SignedInUser, article_id: int, response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    return BookmarkStatus(saved=db.get(Bookmark, (user.id, article_id)) is not None)

@router.put("/me/bookmarks/{article_id}", status_code=204)
def save_bookmark(db: Db, user: SignedInUser, article_id: int):
    visible = select(literal(user.id), Article.id).join(NewsSource).where(
        Article.id == article_id, NewsSource.enabled
    )
    inserted = db.scalar(pg_insert(Bookmark).from_select(
        ["user_id", "article_id"], visible,
    ).on_conflict_do_nothing().returning(Bookmark.article_id))
    if inserted is None and db.get(Bookmark, (user.id, article_id)) is None:
        raise HTTPException(404, "Article not found")
    db.commit()

@router.delete("/me/bookmarks/{article_id}", status_code=204)
def remove_bookmark(db: Db, user: SignedInUser, article_id: int):
    db.execute(delete(Bookmark).where(Bookmark.user_id == user.id, Bookmark.article_id == article_id))
    db.commit()

@router.get("/articles/{article_id}", response_model=ArticleDetail)
def get_article(db: Db, article_id: int):
    row = db.execute(public_articles().where(Article.id == article_id)).one_or_none()
    if row is None:
        raise HTTPException(404, "Article not found")
    article, publisher = row
    view = article_view(article, publisher, article_tags(db, [article.id]).get(article.id, []))
    licenses = {
        "kubernetes": "https://creativecommons.org/licenses/by/4.0/",
        "rust": "/licenses/rust-blog-mit.txt",
    }
    license_url = licenses.get(publisher.slug) if article.feed_text else None
    return ArticleDetail(
        **view.model_dump(), feed_text=article.feed_text, license_url=license_url,
        feed_assets=article.feed_assets,
        enrichment=article_enrichment(db, article.id),
        summary_eligible=summary_eligible(article, publisher),
    )

def summary_eligible(article: Article, publisher: NewsSource) -> bool:
    return bool(
        settings.gemini_api_key and publisher.slug in LICENSED_INPUTS
        and article.feed_text and len(article.feed_text) >= 80
    )


@router.post("/me/articles/{article_id}/summary", response_model=EnrichmentView)
def generate_article_summary(article_id: int, request: Request, db: Db, user: SignedInUser):
    row = db.execute(public_articles().where(Article.id == article_id)).one_or_none()
    if row is None:
        raise HTTPException(404, "Article not found.")
    cached = article_enrichment(db, article_id)
    if cached and cached.provider == "gemini":
        return cached
    if not summary_eligible(*row):
        raise HTTPException(422, "AI summarization is unavailable for this story.")

    rate_limit_auth(request, db, "article-summary", 5)
    run_enrichment(limit=1, article_id=article_id)
    db.expire_all()
    result = article_enrichment(db, article_id)
    if result and result.provider == "gemini":
        return result
    raise HTTPException(503, "The AI summary could not be generated right now. Try again later.")


def article_view(article: Article, publisher: NewsSource, tags: list[TagView]) -> ArticleView:
    return ArticleView(
        id=article.id, title=article.title, original_url=article.original_url,
        published_at=article.published_at, source=SourceView(slug=publisher.slug, name=publisher.name),
        tags=tags,
    )

def article_tags(db: Db, article_ids: list[int]) -> dict[int, list[TagView]]:
    by_article: dict[int, list[TagView]] = {}
    if article_ids:
        tags = db.execute(
            select(ArticleTag.article_id, Tag).join(Tag)
            .where(ArticleTag.article_id.in_(article_ids))
            .order_by(Tag.kind.desc(), Tag.name)
        )
        for article_id, tag in tags:
            by_article.setdefault(article_id, []).append(TagView.model_validate(tag, from_attributes=True))
    return by_article

def article_page(db: Db, query, page: int, page_size: int, *, preview: bool = False) -> ArticlePage:
    preview_column = func.left(Article.feed_text, 600) if preview else literal(None)
    query = query.add_columns(preview_column)
    rows = db.execute(
        query.options(defer(Article.feed_text), defer(Article.feed_assets)).offset((page - 1) * page_size).limit(page_size + 1)
    ).all()
    visible = rows[:page_size]
    by_article = article_tags(db, [article.id for article, _, _ in visible])
    return ArticlePage(
        items=[
            article_view(article, publisher, by_article.get(article.id, [])).model_copy(update={
                "preview": article_preview(body),
            })
            for article, publisher, body in visible
        ],
        page=page,
        has_next=len(rows) > page_size and page < 10000,
    )


def article_preview(body: str | None) -> str | None:
    if not body:
        return None
    lines = (line.strip() for line in body.splitlines())
    words = " ".join(line for line in lines if line and not line.startswith(("## ", "```")))
    return shorten(words, width=215, placeholder="…") or None
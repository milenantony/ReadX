from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import Date, case, cast, delete, func, insert, select, text
from sqlalchemy.orm import Session

from .db import engine
from .models import Article, ArticleTag, NewsSource, TrendSnapshot

DEFAULT_HISTORY_DAYS = 90
TREND_LOCK = 73409116

def utc_today() -> date:
    return datetime.now(timezone.utc).date()

def rebuild_trends(start: date, end: date) -> int:
    if start > end or end >= date.max or (end - start).days >= 366:
        raise ValueError("Trend rebuild range must contain between 1 and 366 days")
    publication_day = cast(func.timezone("UTC", Article.published_at), Date)
    publisher = case(
        (NewsSource.slug.in_(("techcrunch-hiring", "techcrunch-layoffs")), "techcrunch"),
        (NewsSource.slug == "cloudflare-status", "cloudflare"),
        else_=NewsSource.slug,
    )
    start_time = datetime.combine(start, time.min, timezone.utc)
    end_time = datetime.combine(end + timedelta(days=1), time.min, timezone.utc)
    daily = (
        select(ArticleTag.tag_id, publication_day, func.count(), func.count(func.distinct(publisher)))
        .join(Article, Article.id == ArticleTag.article_id)
        .join(NewsSource, NewsSource.id == Article.source_id)
        .where(NewsSource.enabled, Article.published_at >= start_time, Article.published_at < end_time)
        .group_by(ArticleTag.tag_id, publication_day)
    )
    with Session(engine) as db, db.begin():
        db.execute(text("select pg_advisory_xact_lock(:key)"), {"key": TREND_LOCK})
        db.execute(delete(TrendSnapshot).where(TrendSnapshot.day.between(start, end)))
        inserted = insert(TrendSnapshot).from_select(
            ["tag_id", "day", "articles", "sources"], daily,
        ).returning(TrendSnapshot.tag_id).cte("inserted_snapshots")
        return db.scalar(select(func.count()).select_from(inserted))

def refresh_trends(days: int = DEFAULT_HISTORY_DAYS) -> int:
    end = utc_today()
    return rebuild_trends(end - timedelta(days=days - 1), end)

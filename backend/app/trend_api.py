from datetime import date, timedelta
from enum import IntEnum
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import case, func, select

from .models import Tag, TrendSnapshot
from .sessions import Db
from .trends import utc_today

router = APIRouter(prefix="/api/trends", tags=["trends"])
Kind = Literal["technology", "topic"]
Direction = Literal["rising", "stable", "declining"]

class Window(IntEnum):
    WEEK = 7
    FORTNIGHT = 14
    MONTH = 30

class TrendEntry(BaseModel):
    slug: str
    name: str
    articles: int
    publisher_days: int
    attention_score: int
    previous_articles: int
    growth_percent: int | None
    direction: Direction

class TrendReport(BaseModel):
    start: date
    end: date
    previous_start: date
    previous_end: date
    items: list[TrendEntry]

class TrendDay(BaseModel):
    day: date
    articles: int
    publishers: int

class TrendHistory(BaseModel):
    slug: str
    name: str
    days: list[TrendDay]

def direction_for(articles: int, previous: int) -> tuple[Direction, int | None]:
    if not previous:
        return ("rising", None) if articles else ("stable", None)
    growth = round((articles - previous) * 100 / previous)
    direction = "rising" if growth >= 20 else "declining" if growth <= -20 else "stable"
    return direction, growth

@router.get("", response_model=TrendReport)
def trends(
    db: Db, kind: Kind = "technology", days: Window = Window.WEEK,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
):
    end = utc_today() - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    previous_start = start - timedelta(days=days)
    articles = func.sum(case((TrendSnapshot.day >= start, TrendSnapshot.articles), else_=0))
    publishers = func.sum(case((TrendSnapshot.day >= start, TrendSnapshot.sources), else_=0))
    previous = func.sum(case((TrendSnapshot.day < start, TrendSnapshot.articles), else_=0))
    score = articles * 2 + publishers
    rows = db.execute(
        select(Tag.slug, Tag.name, articles, publishers, previous, score)
        .join(TrendSnapshot).where(Tag.kind == kind, TrendSnapshot.day.between(previous_start, end))
        .group_by(Tag.id)
        .order_by(score.desc(), previous.desc(), Tag.name)
        .limit(limit)
    )
    items = []
    for slug, name, count, source_days, prior_count, attention in rows:
        direction, growth = direction_for(count, prior_count)
        items.append(TrendEntry(
            slug=slug, name=name, articles=count, publisher_days=source_days,
            attention_score=attention, previous_articles=prior_count,
            growth_percent=growth, direction=direction,
        ))
    return TrendReport(
        start=start, end=end, previous_start=previous_start,
        previous_end=start - timedelta(days=1), items=items,
    )

@router.get("/{slug}", response_model=TrendHistory)
def trend_history(db: Db, slug: str, kind: Kind = "technology", days: Window = Window.MONTH):
    tag = db.scalar(select(Tag).where(Tag.kind == kind, Tag.slug == slug))
    if tag is None:
        raise HTTPException(404, "Trend not found")
    end = utc_today() - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    records = {
        row.day: row for row in db.scalars(
            select(TrendSnapshot).where(TrendSnapshot.tag_id == tag.id, TrendSnapshot.day.between(start, end))
        )
    }
    history = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        row = records.get(day)
        history.append(TrendDay(day=day, articles=row.articles if row else 0, publishers=row.sources if row else 0))
    return TrendHistory(slug=tag.slug, name=tag.name, days=history)

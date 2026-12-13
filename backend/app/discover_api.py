from collections.abc import Callable
from datetime import datetime, timezone
from threading import Lock
from time import monotonic
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .db import engine
from .models import DiscoveryEntry
from .sessions import Db

router = APIRouter(prefix="/api/discover", tags=["discovery"])

ProjectLanguage = Literal["all", "python", "typescript", "javascript", "go", "rust"]
BlogTopic = Literal["all", "webdev", "python", "devops", "ai", "beginners"]
TECH_TAGS = {
    "ai", "architecture", "backend", "beginners", "cloud", "database", "devops", "frontend",
    "javascript", "opensource", "programming", "python", "rust", "security", "tutorial",
    "typescript", "webdev",
}

CACHE_SECONDS = 1800
STALE_SECONDS = 86400
FAILURE_SECONDS = 60
_cache: dict[tuple[str, str], tuple[float, "DiscoveryPage"]] = {}
_retry_at: dict[tuple[str, str], float] = {}
_locks: dict[tuple[str, str], Lock] = {}
_lock = Lock()


class Project(BaseModel):
    id: int
    full_name: str
    description: str
    language: str | None
    stars: int
    forks: int
    license: str | None
    updated_at: datetime
    topics: list[str]


class BlogPost(BaseModel):
    id: int
    title: str
    description: str
    author: str
    path: str
    published_at: datetime
    reading_time_minutes: int
    tags: list[str]


class DiscoveryPage(BaseModel):
    projects: list[Project] = Field(default_factory=list)
    blogs: list[BlogPost] = Field(default_factory=list)
    updated_at: datetime
    stale: bool = False


def upstream_json(url: str, params: dict):
    response = httpx.get(
        url, params=params, timeout=8,
        headers={"User-Agent": "ReadX Discovery", "Accept": "application/json"},
    )
    response.raise_for_status()
    return response.json()


def load_projects(language: ProjectLanguage) -> DiscoveryPage:
    qualifier = "" if language == "all" else f" language:{language}"
    result = upstream_json("https://api.github.com/search/repositories", {
        "q": f"stars:>500 archived:false fork:false{qualifier}",
        "sort": "stars", "order": "desc", "per_page": 20,
    })
    items = [
        Project(
            id=row["id"], full_name=row["full_name"], description=row["description"].strip(),
            language=row.get("language"), stars=row["stargazers_count"], forks=row["forks_count"],
            license=(row.get("license") or {}).get("spdx_id"), updated_at=row["pushed_at"],
            topics=row.get("topics", [])[:8],
        )
        for row in result["items"] if row.get("description", None)
    ]
    return DiscoveryPage(projects=items, updated_at=datetime.now(timezone.utc))


def load_blogs(topic: BlogTopic) -> DiscoveryPage:
    params = {"top": 30, "per_page": 60}
    if topic != "all":
        params["tag"] = topic
    result = upstream_json("https://dev.to/api/articles", params)
    items = []
    for row in result:
        description = (row.get("description") or "").strip()
        path = row.get("path") or ""
        tags = row.get("tag_list") or []
        if not TECH_TAGS.intersection(tags) or len(description) < 65 or not path.startswith("/") or path.startswith("//"):
            continue
        items.append(BlogPost(
            id=row["id"], title=row["title"], description=description,
            author=row["user"]["name"], path=path, published_at=row["published_at"],
            reading_time_minutes=row["reading_time_minutes"], tags=tags,
        ))
    return DiscoveryPage(blogs=items[:15], updated_at=datetime.now(timezone.utc))


def persist_entries(page: DiscoveryPage):
    rows = [
        {"kind": kind, "id": item.id, "payload": item.model_dump(mode="json")}
        for kind, items in (("projects", page.projects), ("blogs", page.blogs))
        for item in items
    ]
    if rows:
        with Session(engine) as db, db.begin():
            statement = insert(DiscoveryEntry)
            db.execute(statement.on_conflict_do_update(
                index_elements=["kind", "id"], set_={"payload": statement.excluded.payload},
            ), rows)


def cached_page(key: tuple[str, str], load: Callable[[], DiscoveryPage]) -> DiscoveryPage:
    with _lock:
        key_lock = _locks.setdefault(key, Lock())
    with key_lock:
        now = monotonic()
        entry = _cache.get(key)
        if entry and now - entry[0] < CACHE_SECONDS:
            return entry[1]
        if now >= _retry_at.get(key, 0):
            try:
                result = load()
            except (httpx.HTTPError, KeyError, TypeError, ValueError):
                _retry_at[key] = monotonic() + FAILURE_SECONDS
            else:
                persist_entries(result)
                _cache[key] = (monotonic(), result)
                return result
        if entry and now - entry[0] < STALE_SECONDS:
            return entry[1].model_copy(update={"stale": True})
        raise HTTPException(503, "Discovery is temporarily unavailable. Try again in a minute.")


@router.get("/projects", response_model=DiscoveryPage)
def projects(language: ProjectLanguage = "all"):
    return cached_page(("projects", language), lambda: load_projects(language))


@router.get("/blogs", response_model=DiscoveryPage)
def blogs(topic: BlogTopic = "all"):
    return cached_page(("blogs", topic), lambda: load_blogs(topic))


@router.get("/{kind}/{entry_id}", response_model=Project | BlogPost)
def discovery_entry(kind: Literal["projects", "blogs"], entry_id: int, db: Db):
    if not 0 < entry_id < 2**63:
        raise HTTPException(404, "Discovery entry not found.")
    item = db.get(DiscoveryEntry, (kind, entry_id))
    if item is None:
        raise HTTPException(404, "Discovery entry not found.")
    return item.payload
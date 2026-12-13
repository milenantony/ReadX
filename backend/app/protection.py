from datetime import datetime, timedelta, timezone
from hashlib import sha256
from time import monotonic
import logging
from uuid import uuid4

from fastapi import HTTPException, Request
from sqlalchemy import case, delete, or_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from starlette.responses import JSONResponse

from .db import engine, settings
from .models import AuthThrottle, LoginSession

log = logging.getLogger("readx.http")
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

async def protect_requests(request: Request, call_next):
    started = monotonic()
    request_id = uuid4().hex
    path = request.url.path
    origin = request.headers.get("origin")
    if settings.app_env == "production" and path.startswith("/api/") and request.method not in SAFE_METHODS and (
        (origin is not None and origin != settings.public_origin)
        or request.headers.get("sec-fetch-site") == "cross-site"
    ):
        response = JSONResponse({"detail": "Cross-origin request rejected"}, status_code=403)
    else:
        response = await call_next(request)

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if path.startswith(("/api/auth/", "/api/me/")):
        response.headers["Cache-Control"] = "private, no-store"
    if settings.app_env == "production":
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https://kubernetes.io; connect-src 'self'; base-uri 'none'; "
            "object-src 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    if settings.app_env == "production" and path.startswith("/api/"):
        route = request.scope.get("route")
        log.info(
            "request_id=%s method=%s route=%s status=%s elapsed_ms=%.1f",
            request_id, request.method, getattr(route, "path", "unmatched"),
            response.status_code, (monotonic() - started) * 1000,
        )
    return response

def rate_limit_auth(request: Request, db: Session, operation: str, limit: int) -> None:
    address = request.client.host if request.client else "unknown"
    bucket = operation + ":" + sha256(address.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    window = now.replace(minute=(now.minute // 10) * 10, second=0, microsecond=0)
    same_window = AuthThrottle.window_start == window
    statement = insert(AuthThrottle).values(bucket=bucket, window_start=window, attempts=1)
    attempts = db.scalar(statement.on_conflict_do_update(
        index_elements=[AuthThrottle.bucket],
        set_={
            "window_start": window,
            "attempts": case((same_window, AuthThrottle.attempts + 1), else_=1),
        },
        where=or_(AuthThrottle.window_start < window, same_window & (AuthThrottle.attempts < limit)),
    ).returning(AuthThrottle.attempts))
    db.commit()
    if attempts is None:
        retry_after = max(1, int((window + timedelta(minutes=10) - now).total_seconds()))
        raise HTTPException(429, "Too many attempts. Try again later.", headers={"Retry-After": str(retry_after)})

def purge_expired_auth() -> None:
    now = datetime.now(timezone.utc)
    with Session(engine) as db, db.begin():
        db.execute(delete(LoginSession).where(LoginSession.expires_at <= now))
        db.execute(delete(AuthThrottle).where(AuthThrottle.window_start < now - timedelta(days=1)))

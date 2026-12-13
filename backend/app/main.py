from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field
from pwdlib import PasswordHash
from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .db import settings
from .discover_api import router as discover_router
from .models import LoginSession, User
from .news_api import router as news_router
from .sessions import CookieToken, Db, SignedInUser, token_hash
from .trend_api import router as trend_router
from .protection import protect_requests, rate_limit_auth

production = settings.app_env == "production"
app = FastAPI(
    title="ReadX", docs_url=None if production else "/docs",
    redoc_url=None if production else "/redoc", openapi_url=None if production else "/openapi.json",
)
if production:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[urlsplit(settings.public_origin).hostname])
app.middleware("http")(protect_requests)
app.include_router(news_router)
app.include_router(discover_router)
app.include_router(trend_router)
passwords = PasswordHash.recommended()
dummy_hash = passwords.hash(token_urlsafe())
session_lifetime = timedelta(days=7)

class Credentials(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)

class Account(BaseModel):
    id: int
    email: EmailStr

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/ready")
def readiness(db: Db):
    try:
        db.execute(text("select 1"))
    except SQLAlchemyError:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ready"}

@app.post("/api/auth/register", response_model=Account, status_code=201)
def register(credentials: Credentials, db: Db, request: Request):
    if production:
        rate_limit_auth(request, db, "register", settings.registration_attempts_per_window)
    user = User(email=credentials.email.lower(), password_hash=passwords.hash(credentials.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Email already registered") from error
    db.refresh(user)
    return user

@app.post("/api/auth/login", response_model=Account)
def login(credentials: Credentials, response: Response, db: Db, request: Request, token: CookieToken = None):
    if production:
        rate_limit_auth(request, db, "login", settings.login_attempts_per_window)
    user = db.scalar(select(User).where(User.email == credentials.email.lower()))
    valid = passwords.verify(credentials.password, user.password_hash if user else dummy_hash)
    if not valid or user is None:
        raise HTTPException(401, "Invalid email or password")
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))
    new_token = token_urlsafe(32)
    db.add(LoginSession(
        token_hash=token_hash(new_token),
        user_id=user.id,
        expires_at=datetime.now(timezone.utc) + session_lifetime,
    ))
    db.commit()
    response.set_cookie(
        "readx_session", new_token, max_age=int(session_lifetime.total_seconds()),
        httponly=True, secure=settings.cookie_secure, samesite="strict",
    )
    return user

@app.get("/api/auth/me", response_model=Account)
def current_user(user: SignedInUser):
    return user

@app.post("/api/auth/logout", status_code=204)
def logout(response: Response, db: Db, token: CookieToken = None):
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))
        db.commit()
    response.delete_cookie(
        "readx_session", httponly=True, secure=settings.cookie_secure, samesite="strict"
    )

if settings.frontend_dist:
    bundle = settings.frontend_dist.resolve()
    if not (bundle / "index.html").is_file():
        raise RuntimeError("FRONTEND_DIST must point to the built ReadX frontend")
    app.mount("/assets", StaticFiles(directory=bundle / "assets"), name="frontend-assets")

    if (bundle / "licenses").is_dir():
        app.mount("/licenses", StaticFiles(directory=bundle / "licenses"), name="frontend-licenses")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "API route not found")
        return FileResponse(bundle / "index.html", headers={"Cache-Control": "no-cache"})

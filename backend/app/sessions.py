from datetime import datetime, timezone
from hashlib import sha256
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from .db import get_db
from .models import LoginSession, User

Db = Annotated[Session, Depends(get_db)]
CookieToken = Annotated[str | None, Cookie(alias="readx_session")]

def token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()

def signed_in_user(db: Db, token: CookieToken = None) -> User:
    session = db.get(LoginSession, token_hash(token)) if token else None
    if session is None or session.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(401, "Sign in required")
    return db.get(User, session.user_id)

SignedInUser = Annotated[User, Depends(signed_in_user)]

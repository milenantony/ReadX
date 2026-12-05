from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.db import engine, settings
from app.main import app
from app.models import AuthThrottle
from app.protection import rate_limit_auth

def test_security_headers_and_cross_origin_mutation(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "public_origin", "https://readx.example")
    with TestClient(app) as client:
        rejected = client.post("/api/auth/logout", headers={"Origin": "https://other.example"})
        assert rejected.status_code == 403
        assert rejected.headers["cache-control"] == "private, no-store"
        assert "frame-ancestors 'none'" in rejected.headers["content-security-policy"]
        assert rejected.headers["x-request-id"]
        assert "max-age" in rejected.headers["strict-transport-security"]
        accepted = client.post("/api/auth/logout", headers={"Origin": settings.public_origin})
        assert accepted.status_code == 204
        assert client.get("/api/ready").json() == {"status": "ready"}

def test_auth_rate_limit_is_atomic():
    operation = f"test-{uuid4().hex[:6]}"
    request = Request({"type": "http", "client": ("192.0.2.10", 12000), "headers": []})

    def attempt(_):
        with Session(engine) as db:
            try:
                rate_limit_auth(request, db, operation, 3)
                return 200
            except HTTPException as error:
                assert int(error.headers["Retry-After"]) > 0
                return error.status_code

    try:
        with ThreadPoolExecutor(max_workers=5) as executor:
            assert sorted(executor.map(attempt, range(5))) == [200, 200, 200, 429, 429]
    finally:
        with Session(engine) as db, db.begin():
            db.execute(delete(AuthThrottle).where(AuthThrottle.bucket.startswith(operation + ":")))

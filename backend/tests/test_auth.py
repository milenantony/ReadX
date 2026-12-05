from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

def test_account_lifecycle():
    with TestClient(app) as client:
        credentials = {"email": f"{uuid4()}@example.com", "password": "test-password"}
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/api/auth/me").status_code == 401
        assert client.post("/api/auth/register", json={**credentials, "email": "invalid"}).status_code == 422
        registration = client.post("/api/auth/register", json=credentials)
        assert registration.status_code == 201
        assert registration.json() == {"id": registration.json()["id"], "email": credentials["email"]}
        assert client.post("/api/auth/register", json=credentials).status_code == 409
        assert client.post("/api/auth/login", json={**credentials, "password": "incorrect"}).status_code == 401
        login = client.post("/api/auth/login", json=credentials)
        assert login.status_code == 200
        assert "HttpOnly" in login.headers["set-cookie"]
        token = client.cookies.get("readx_session")
        assert client.get("/api/auth/me").json() == registration.json()
        assert client.post("/api/auth/logout").status_code == 204
        client.cookies.set("readx_session", token)
        assert client.get("/api/auth/me").status_code == 401

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, Response

from app.adapters.storage import LocalStorageAdapter
from app.core.auth import TokenVerifier
from app.core.config import Settings
from app.core.database import SQLiteStore
from app.main import create_app

_ACCESS_TOKEN = "e2e-test-access-token"
_USER_ID = UUID("31e53d94-04c6-40b1-af1b-78b942e1a389")
_USER = {
    "id": str(_USER_ID),
    "aud": "authenticated",
    "role": "authenticated",
    "email": "e2e@example.test",
    "email_confirmed_at": "2026-01-01T00:00:00Z",
    "created_at": "2026-01-01T00:00:00Z",
    "app_metadata": {"provider": "email", "providers": ["email"]},
    "user_metadata": {},
}


class E2ETokenVerifier(TokenVerifier):
    def __init__(self) -> None:
        pass

    def verify(self, token: str) -> UUID:
        if token != _ACCESS_TOKEN:
            raise HTTPException(status_code=401, detail="Invalid e2e token")
        return _USER_ID


settings = Settings(
    app_env="test",
    frontend_url="http://127.0.0.1:3001",
    supabase_url="http://127.0.0.1:8000",
    supabase_anon_key="e2e-public-key",
    supabase_service_role_key="e2e-server-only-test-key",
    storage_bucket="user-documents",
    max_upload_mb=10,
    allowed_upload_types=frozenset({"pdf", "png", "jpg", "jpeg", "txt"}),
    rate_limit_per_minute=1000,
    llm_provider="mock",
    gemini_api_key=None,
    gemini_model="gemini-2.5-flash",
)

app = create_app(
    settings,
    store=SQLiteStore(Path(".data") / "e2e-tests.sqlite3"),
    storage=LocalStorageAdapter(Path(".data") / "e2e-files"),
    token_verifier=E2ETokenVerifier(),
)


def _session_response() -> dict[str, object]:
    app.state.store.ensure_user(_USER_ID)
    return {
        "access_token": _ACCESS_TOKEN,
        "token_type": "bearer",
        "expires_in": 3600,
        "expires_at": 2_000_000_000,
        "refresh_token": "e2e-test-refresh-token",
        "user": _USER,
    }


@app.post("/auth/v1/signup")
async def signup(request: Request) -> dict[str, object]:
    del request
    return _session_response()


@app.post("/auth/v1/token")
async def token(request: Request) -> dict[str, object]:
    del request
    return _session_response()


@app.get("/auth/v1/user")
async def user(request: Request) -> JSONResponse:
    if request.headers.get("authorization") != f"Bearer {_ACCESS_TOKEN}":
        return JSONResponse(status_code=401, content={"message": "Invalid test session"})
    return JSONResponse(content=_USER)


@app.post("/auth/v1/logout")
async def logout() -> Response:
    return Response(status_code=204)


@app.post("/auth/v1/recover")
async def recover() -> dict[str, str]:
    return {}

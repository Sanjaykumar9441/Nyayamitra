from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from app.core.auth import TokenVerifier
from app.core.config import Settings


def production_settings() -> Settings:
    return Settings(
        app_env="test",
        demo_mode=False,
        frontend_url="https://nyayamitra.example",
        supabase_url="https://project.supabase.co",
        supabase_anon_key="public-key",
        supabase_service_role_key="server-secret",
        storage_bucket="user-documents",
        max_upload_mb=1,
        allowed_upload_types=frozenset({"pdf"}),
        rate_limit_per_minute=30,
        data_directory=Path("."),
        demo_auth_secret="unused-in-production",
    )


@pytest.mark.parametrize(
    ("role", "is_anonymous", "valid"),
    [
        ("authenticated", False, True),
        ("anon", False, False),
        ("authenticated", True, False),
    ],
)
def test_supabase_verification_accepts_only_non_anonymous_user_tokens(
    monkeypatch: pytest.MonkeyPatch,
    role: str,
    is_anonymous: bool,
    valid: bool,
) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()

    class StaticJwksClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            return

        def get_signing_key_from_jwt(self, token: str) -> SimpleNamespace:
            return SimpleNamespace(key=public_key)

    monkeypatch.setattr(jwt, "PyJWKClient", StaticJwksClient)
    settings = production_settings()
    verifier = TokenVerifier(settings)
    now = datetime.now(UTC)
    user_id = uuid4()
    token = jwt.encode(
        {
            "sub": str(user_id),
            "iss": settings.jwt_issuer,
            "aud": "authenticated",
            "role": role,
            "is_anonymous": is_anonymous,
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        private_key,
        algorithm="RS256",
    )

    if valid:
        assert verifier.verify(token) == user_id
    else:
        with pytest.raises(HTTPException) as error:
            verifier.verify(token)
        assert error.value.status_code == 401

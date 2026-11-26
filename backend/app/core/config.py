from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized not in {"true", "false"}:
        raise ValueError(f"{name} must be 'true' or 'false'")
    return normalized == "true"


@dataclass(frozen=True, slots=True)
class Settings:
    app_env: str
    demo_mode: bool
    frontend_url: str
    supabase_url: str | None
    supabase_anon_key: str | None
    supabase_service_role_key: str | None
    storage_bucket: str
    max_upload_mb: int
    allowed_upload_types: frozenset[str]
    rate_limit_per_minute: int
    data_directory: Path
    demo_auth_secret: str

    @property
    def jwt_issuer(self) -> str:
        if self.supabase_url is None:
            return ""
        return f"{self.supabase_url.rstrip('/')}/auth/v1"

    @property
    def jwt_jwks_url(self) -> str:
        return f"{self.jwt_issuer}/.well-known/jwks.json"

    @classmethod
    def from_env(cls) -> Settings:
        demo_mode = _read_bool("APP_DEMO_MODE", True)
        supabase_url = os.getenv("SUPABASE_URL", "").strip() or None
        anon_key = os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY", "").strip() or None
        service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip() or None
        if not demo_mode and (supabase_url is None or service_role_key is None or anon_key is None):
            raise ValueError(
                "APP_DEMO_MODE=false requires SUPABASE_URL, "
                "NEXT_PUBLIC_SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY"
            )
        if not demo_mode and supabase_url is not None and not supabase_url.startswith("https://"):
            raise ValueError("SUPABASE_URL must use HTTPS outside demo mode")

        max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "10"))
        rate_limit = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
        if max_upload_mb < 1:
            raise ValueError("MAX_UPLOAD_MB must be at least 1")
        if rate_limit < 1:
            raise ValueError("RATE_LIMIT_PER_MINUTE must be at least 1")

        allowed_types = frozenset(
            item.strip().lower().lstrip(".")
            for item in os.getenv("ALLOWED_UPLOAD_TYPES", "pdf,png,jpg,jpeg,txt").split(",")
            if item.strip()
        )
        if not allowed_types:
            raise ValueError("ALLOWED_UPLOAD_TYPES must include at least one file type")

        backend_directory = Path(__file__).resolve().parents[2]
        data_directory = Path(
            os.getenv("DEMO_DATA_DIRECTORY", str(backend_directory / ".data"))
        ).expanduser()
        demo_auth_secret = os.getenv("DEMO_AUTH_SECRET") or secrets.token_urlsafe(48)
        if demo_mode and len(demo_auth_secret.encode("utf-8")) < 32:
            raise ValueError("DEMO_AUTH_SECRET must be at least 32 bytes")

        return cls(
            app_env=os.getenv("APP_ENV", "development").strip(),
            demo_mode=demo_mode,
            frontend_url=os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/"),
            supabase_url=supabase_url.rstrip("/") if supabase_url else None,
            supabase_anon_key=anon_key,
            supabase_service_role_key=service_role_key,
            storage_bucket=os.getenv("STORAGE_BUCKET", "user-documents").strip()
            or "user-documents",
            max_upload_mb=max_upload_mb,
            allowed_upload_types=allowed_types,
            rate_limit_per_minute=rate_limit,
            data_directory=data_directory,
            demo_auth_secret=demo_auth_secret,
        )

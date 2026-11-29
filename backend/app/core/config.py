from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    app_env: str
    frontend_url: str
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    storage_bucket: str
    max_upload_mb: int
    allowed_upload_types: frozenset[str]
    rate_limit_per_minute: int
    llm_provider: str
    gemini_api_key: str | None
    gemini_model: str

    @property
    def jwt_issuer(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1"

    @property
    def jwt_jwks_url(self) -> str:
        return f"{self.jwt_issuer}/.well-known/jwks.json"

    @classmethod
    def from_env(cls) -> Settings:
        supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
        anon_key = os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY", "").strip()
        service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        if not supabase_url or not anon_key or not service_role_key:
            raise ValueError(
                "SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY, and "
                "SUPABASE_SERVICE_ROLE_KEY are required"
            )
        if not supabase_url.startswith("https://"):
            raise ValueError("SUPABASE_URL must use HTTPS")

        llm_provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
        if llm_provider not in {"gemini", "mock"}:
            raise ValueError("LLM_PROVIDER must be 'gemini' or 'mock'")
        gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip() or None
        if llm_provider == "gemini" and gemini_api_key is None:
            raise ValueError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")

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

        return cls(
            app_env=os.getenv("APP_ENV", "development").strip(),
            frontend_url=os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/"),
            supabase_url=supabase_url,
            supabase_anon_key=anon_key,
            supabase_service_role_key=service_role_key,
            storage_bucket=os.getenv("STORAGE_BUCKET", "user-documents").strip()
            or "user-documents",
            max_upload_mb=max_upload_mb,
            allowed_upload_types=allowed_types,
            rate_limit_per_minute=rate_limit,
            llm_provider=llm_provider,
            gemini_api_key=gemini_api_key,
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
            or "gemini-2.5-flash",
        )

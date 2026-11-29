from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import RequestResponseEndpoint

from app.adapters.embeddings import EmbeddingsAdapter, LocalHashEmbeddings
from app.adapters.llm import GeminiExtractiveAnswerProvider
from app.adapters.storage import (
    StorageAdapter,
    StorageError,
    SupabaseStorageAdapter,
)
from app.api.v1.router import router as api_router
from app.core.auth import TokenVerifier
from app.core.config import Settings
from app.core.database import DataStore, StoreError, SupabaseRestStore
from app.core.rate_limit import FixedWindowRateLimiter
from app.services.knowledge import (
    GroundedAnswerProvider,
    KnowledgeService,
    MockGroundedAnswerProvider,
)

logger = logging.getLogger("nyayamitra.api")


def create_app(
    settings: Settings | None = None,
    store: DataStore | None = None,
    storage: StorageAdapter | None = None,
    embeddings: EmbeddingsAdapter | None = None,
    answer_provider: GroundedAnswerProvider | None = None,
    token_verifier: TokenVerifier | None = None,
) -> FastAPI:
    configured = settings or Settings.from_env()
    if store is None:
        store = SupabaseRestStore(
            configured.supabase_url,
            configured.supabase_service_role_key,
        )
    if storage is None:
        storage = SupabaseStorageAdapter(
            configured.supabase_url,
            configured.supabase_anon_key,
            configured.storage_bucket,
        )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        store.initialize()
        application.state.settings = configured
        application.state.store = store
        application.state.storage = storage
        application.state.verifier = token_verifier or TokenVerifier(configured)
        application.state.rate_limiter = FixedWindowRateLimiter(configured.rate_limit_per_minute)
        application.state.knowledge_service = KnowledgeService(
            store,
            embeddings or LocalHashEmbeddings(),
        )
        if answer_provider is not None:
            application.state.answer_provider = answer_provider
        elif configured.llm_provider == "gemini" and configured.gemini_api_key:
            application.state.answer_provider = GeminiExtractiveAnswerProvider(
                configured.gemini_api_key,
                configured.gemini_model,
            )
        else:
            application.state.answer_provider = MockGroundedAnswerProvider()
        try:
            yield
        finally:
            storage.close()
            store.close()

    application = FastAPI(
        title="NyayaMitra API",
        description=(
            "Authenticated APIs with verified-source retrieval and a document studio. "
            "The default answer provider returns only verbatim excerpts from reviewed "
            "official sources; document extraction is limited to selectable PDF text and "
            "draft templates are generic, unreviewed starting points."
        ),
        version="0.4.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[configured.frontend_url],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "apikey",
            "x-client-info",
            "x-supabase-api-version",
            "X-Document-Filename",
            "X-Document-Processing-Consent",
        ],
    )
    application.include_router(api_router)

    @application.middleware("http")
    async def enforce_rate_limits_and_audit(
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        path = request.url.path
        if path in {"/docs", "/openapi.json", "/redoc"} or path.startswith("/docs/oauth2-redirect"):
            return await call_next(request)
        if not path.startswith("/api/v1/") and path != "/health":
            return await call_next(request)

        client_host = request.client.host if request.client is not None else "unknown"
        allowed, remaining, retry_after = request.app.state.rate_limiter.check(client_host)
        if allowed:
            response = await call_next(request)
            response.headers["X-RateLimit-Limit"] = str(configured.rate_limit_per_minute)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
        else:
            response = JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded; retry shortly."},
                headers={"Retry-After": str(retry_after)},
            )

        route = request.scope.get("route")
        route_path = getattr(route, "path", "unmatched")
        action = f"{request.method} {route_path}" if isinstance(route_path, str) else "unmatched"
        user_id = getattr(request.state, "user_id", None)
        request.app.state.store.insert_row(
            "audit_events",
            {
                "id": str(uuid4()),
                "user_id": user_id,
                "action": action,
                "resource_type": "api_request",
                "resource_id": None,
                "timestamp": datetime.now(UTC).isoformat(),
            },
        )
        return response

    @application.exception_handler(StoreError)
    async def store_error_handler(request: Request, error: StoreError) -> JSONResponse:
        del request
        logger.error("Application data store request failed: %s", error)
        return JSONResponse(
            status_code=503,
            content={"detail": "Application data is temporarily unavailable."},
        )

    @application.exception_handler(StorageError)
    async def storage_error_handler(request: Request, error: StorageError) -> JSONResponse:
        del request
        logger.error("Private storage request failed: %s", error)
        return JSONResponse(
            status_code=502,
            content={"detail": "Private document storage is temporarily unavailable."},
        )

    @application.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()

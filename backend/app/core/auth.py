from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError

from app.core.config import Settings

_bearer = HTTPBearer(auto_error=False)
_DEMO_ISSUER = "nyayamitra-demo"
_DEMO_AUDIENCE = "nyayamitra-api"


@dataclass(frozen=True, slots=True)
class Principal:
    user_id: UUID
    access_token: str


class TokenVerifier:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._jwks = (
            jwt.PyJWKClient(settings.jwt_jwks_url, cache_keys=True, lifespan=300)
            if not settings.demo_mode
            else None
        )

    def issue_demo_token(self, user_id: UUID) -> tuple[str, int]:
        if not self._settings.demo_mode:
            raise RuntimeError("Demo tokens are disabled")
        now = datetime.now(UTC)
        expires_in = 3600
        token = jwt.encode(
            {
                "sub": str(user_id),
                "iss": _DEMO_ISSUER,
                "aud": _DEMO_AUDIENCE,
                "iat": now,
                "exp": now + timedelta(seconds=expires_in),
            },
            self._settings.demo_auth_secret,
            algorithm="HS256",
        )
        return token, expires_in

    def verify(self, token: str) -> UUID:
        try:
            if self._settings.demo_mode:
                claims = jwt.decode(
                    token,
                    self._settings.demo_auth_secret,
                    algorithms=["HS256"],
                    audience=_DEMO_AUDIENCE,
                    issuer=_DEMO_ISSUER,
                )
            else:
                if self._jwks is None:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Authentication key service is unavailable",
                    )
                signing_key = self._jwks.get_signing_key_from_jwt(token)
                claims = jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=["ES256", "RS256"],
                    audience="authenticated",
                    issuer=self._settings.jwt_issuer,
                )
                if claims.get("role") != "authenticated" or claims.get("is_anonymous") is True:
                    raise jwt.InvalidTokenError(
                        "A non-anonymous authenticated-user session is required"
                    )
            return UUID(str(claims["sub"]))
        except PyJWKClientConnectionError as error:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication key service is unavailable",
            ) from error
        except (jwt.InvalidTokenError, PyJWKClientError, KeyError, ValueError) as error:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
                headers={"WWW-Authenticate": "Bearer"},
            ) from error


def get_current_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Principal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer authentication is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = request.app.state.verifier.verify(credentials.credentials)
    request.state.user_id = str(user_id)
    return Principal(user_id=user_id, access_token=credentials.credentials)

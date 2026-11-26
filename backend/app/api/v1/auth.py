from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.api.v1.dependencies import SettingsDependency, StoreDependency
from app.core.auth import TokenVerifier
from app.models.schemas import DemoSessionResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/demo", response_model=DemoSessionResponse, status_code=status.HTTP_201_CREATED)
def create_demo_session(
    settings: SettingsDependency,
    store: StoreDependency,
) -> DemoSessionResponse:
    if not settings.demo_mode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    user_id = uuid4()
    token, expires_in = TokenVerifier(settings).issue_demo_token(user_id)
    store.ensure_user(user_id)
    return DemoSessionResponse(
        access_token=token,
        expires_in=expires_in,
        user_id=user_id,
    )

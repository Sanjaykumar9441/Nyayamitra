from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.api.v1.dependencies import CurrentPrincipal, StoreDependency

router = APIRouter(prefix="/profile", tags=["profile"])


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=120)
    preferred_language: Literal["en", "te"] | None = None

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class ProfileResponse(BaseModel):
    id: UUID
    email: str | None
    display_name: str | None
    preferred_language: Literal["en", "te"]


def _profile(row: dict[str, object]) -> ProfileResponse:
    return ProfileResponse.model_validate(row)


@router.get("", response_model=ProfileResponse)
def get_profile(principal: CurrentPrincipal, store: StoreDependency) -> ProfileResponse:
    user_id = str(principal.user_id)
    row = store.get_row("users", {"id": user_id})
    if row is None:
        store.ensure_user(principal.user_id)
        row = store.get_row("users", {"id": user_id})
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The authenticated profile could not be initialized.",
        )
    return _profile(row)


@router.patch("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> ProfileResponse:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one profile field must be provided.",
        )
    changes["updated_at"] = datetime.now(UTC).isoformat()
    filters = {"id": str(principal.user_id)}
    if store.get_row("users", filters) is None:
        store.ensure_user(principal.user_id)
    if not store.update_rows("users", filters, changes):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The authenticated profile could not be updated.",
        )
    row = store.get_row("users", filters)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The authenticated profile could not be read.",
        )
    return _profile(row)

from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.adapters.storage import StorageAdapter
from app.core.auth import Principal, get_current_principal
from app.core.config import Settings
from app.core.database import DataStore


def get_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def get_store(request: Request) -> DataStore:
    return cast(DataStore, request.app.state.store)


def get_storage(request: Request) -> StorageAdapter:
    return cast(StorageAdapter, request.app.state.storage)


CurrentPrincipal = Annotated[Principal, Depends(get_current_principal)]
SettingsDependency = Annotated[Settings, Depends(get_settings)]
StoreDependency = Annotated[DataStore, Depends(get_store)]
StorageDependency = Annotated[StorageAdapter, Depends(get_storage)]

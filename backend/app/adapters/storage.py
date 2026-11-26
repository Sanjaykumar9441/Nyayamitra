from __future__ import annotations

from pathlib import Path
from typing import Protocol
from urllib.parse import quote
from uuid import UUID

import httpx


class StorageError(RuntimeError):
    pass


class StorageObjectNotFound(StorageError):
    pass


class StorageAdapter(Protocol):
    def save(
        self,
        user_id: UUID,
        document_id: UUID,
        filename: str,
        content_type: str,
        content: bytes,
    ) -> str: ...

    def read(self, storage_path: str) -> bytes: ...

    def delete(self, storage_path: str) -> None: ...

    def close(self) -> None: ...


class LocalStorageAdapter:
    def __init__(self, root: Path) -> None:
        self._root = root.resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _path(self, storage_path: str) -> Path:
        candidate = (self._root / Path(storage_path)).resolve()
        if not candidate.is_relative_to(self._root):
            raise StorageError("Invalid storage path")
        return candidate

    def save(
        self,
        user_id: UUID,
        document_id: UUID,
        filename: str,
        content_type: str,
        content: bytes,
    ) -> str:
        del content_type
        storage_path = f"{user_id}/{document_id}/{filename}"
        path = self._path(storage_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("xb") as file:
                file.write(content)
        except OSError as error:
            raise StorageError("Could not save uploaded file") from error
        return storage_path

    def read(self, storage_path: str) -> bytes:
        path = self._path(storage_path)
        try:
            return path.read_bytes()
        except FileNotFoundError as error:
            raise StorageObjectNotFound("Stored file was not found") from error
        except OSError as error:
            raise StorageError("Could not read stored file") from error

    def delete(self, storage_path: str) -> None:
        path = self._path(storage_path)
        try:
            path.unlink()
        except FileNotFoundError as error:
            raise StorageObjectNotFound("Stored file was not found") from error
        except OSError as error:
            raise StorageError("Could not delete stored file") from error
        parent = path.parent
        if parent.exists() and not any(parent.iterdir()):
            parent.rmdir()

    def close(self) -> None:
        return


class SupabaseStorageAdapter:
    def __init__(self, supabase_url: str, service_role_key: str, bucket: str) -> None:
        self._bucket = bucket
        self._client = httpx.Client(
            base_url=f"{supabase_url.rstrip('/')}/storage/v1/",
            headers={
                "apikey": service_role_key,
                "Authorization": f"Bearer {service_role_key}",
            },
            timeout=30,
        )

    def _object_url(self, storage_path: str) -> str:
        return f"object/{quote(self._bucket, safe='')}/{quote(storage_path, safe='/')}"

    def save(
        self,
        user_id: UUID,
        document_id: UUID,
        filename: str,
        content_type: str,
        content: bytes,
    ) -> str:
        storage_path = f"{user_id}/{document_id}/{filename}"
        try:
            response = self._client.post(
                self._object_url(storage_path),
                content=content,
                headers={"Content-Type": content_type, "x-upsert": "false"},
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise StorageError("Could not save uploaded file") from error
        return storage_path

    def read(self, storage_path: str) -> bytes:
        try:
            response = self._client.get(self._object_url(storage_path))
            if response.status_code == 404:
                raise StorageObjectNotFound("Stored file was not found")
            response.raise_for_status()
            return response.content
        except StorageObjectNotFound:
            raise
        except httpx.HTTPError as error:
            raise StorageError("Could not read stored file") from error

    def delete(self, storage_path: str) -> None:
        try:
            response = self._client.delete(self._object_url(storage_path))
            if response.status_code == 404:
                raise StorageObjectNotFound("Stored file was not found")
            response.raise_for_status()
        except StorageObjectNotFound:
            raise
        except httpx.HTTPError as error:
            raise StorageError("Could not delete stored file") from error

    def close(self) -> None:
        self._client.close()

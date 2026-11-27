from __future__ import annotations

from uuid import uuid4

import pytest

from app.adapters.storage import StorageError, SupabaseStorageAdapter


class FakeResponse:
    status_code = 200
    content = b"document"

    def raise_for_status(self) -> None:
        return


class FakeClient:
    def __init__(self, **kwargs: object) -> None:
        self.init_kwargs = kwargs
        self.calls: list[tuple[str, dict[str, str]]] = []

    def post(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append(("POST", kwargs["headers"]))  # type: ignore[arg-type]
        return FakeResponse()

    def get(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append(("GET", kwargs["headers"]))  # type: ignore[arg-type]
        return FakeResponse()

    def delete(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append(("DELETE", kwargs["headers"]))  # type: ignore[arg-type]
        return FakeResponse()

    def close(self) -> None:
        return


def test_supabase_storage_uses_request_user_token_and_never_service_role(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.adapters.storage.httpx.Client", FakeClient)
    storage = SupabaseStorageAdapter("https://project.supabase.co", "public-key", "user-documents")
    user_id = uuid4()
    document_id = uuid4()

    path = storage.save(user_id, document_id, "file.pdf", "application/pdf", b"pdf", "user-jwt")
    assert storage.read(path, "user-jwt") == b"document"
    storage.delete(path, "user-jwt")

    client = storage._client
    assert client.init_kwargs["headers"] == {"apikey": "public-key"}
    assert [call[1]["Authorization"] for call in client.calls] == [
        "Bearer user-jwt",
        "Bearer user-jwt",
        "Bearer user-jwt",
    ]


def test_supabase_storage_rejects_missing_user_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.adapters.storage.httpx.Client", FakeClient)
    storage = SupabaseStorageAdapter("https://project.supabase.co", "public-key", "user-documents")
    with pytest.raises(StorageError, match="user token is required"):
        storage.read("user/document/file.pdf")

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

import fitz
import pytest
from docx import Document as WordDocument
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.adapters.embeddings import LocalHashEmbeddings
from app.adapters.storage import LocalStorageAdapter, StorageError, StorageObjectNotFound
from app.core.config import Settings
from app.core.database import SQLiteStore
from app.core.rate_limit import FixedWindowRateLimiter
from app.main import create_app

_LEGAL_ANSWER_EVALUATION = json.loads(
    (Path(__file__).parent / "fixtures" / "legal_answer_evaluation.json").read_text(
        encoding="utf-8"
    )
)


def build_settings(_data_directory: Path, rate_limit: int = 100) -> Settings:
    return Settings(
        app_env="test",
        frontend_url="http://localhost:3000",
        supabase_url="https://project.supabase.co",
        supabase_anon_key="test-anon-key",
        supabase_service_role_key="test-service-role-key",
        storage_bucket="user-documents",
        max_upload_mb=1,
        allowed_upload_types=frozenset({"pdf", "png", "jpg", "jpeg", "txt"}),
        rate_limit_per_minute=rate_limit,
        llm_provider="mock",
        gemini_api_key=None,
        gemini_model="gemini-2.5-flash",
    )


class StaticTokenVerifier:
    def __init__(self) -> None:
        self._tokens: dict[str, UUID] = {}

    def register(self, token: str, user_id: UUID) -> None:
        self._tokens[token] = user_id

    def verify(self, token: str) -> UUID:
        if token not in self._tokens:
            raise HTTPException(status_code=401, detail="Invalid test token")
        return self._tokens[token]


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    application = create_app(
        build_settings(tmp_path),
        store=SQLiteStore(tmp_path / "test.sqlite3"),
        storage=LocalStorageAdapter(tmp_path / "private-files"),
    )
    with TestClient(application) as test_client:
        test_client.app.state.verifier = StaticTokenVerifier()
        yield test_client


def _make_test_user(client: TestClient) -> tuple[str, str]:
    user_id = uuid4()
    token = str(uuid4())
    client.app.state.store.ensure_user(user_id)
    client.app.state.verifier.register(token, user_id)
    return token, str(user_id)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_authenticated_profile_is_owner_scoped_and_rejects_email_changes(
    client: TestClient,
) -> None:
    token, user_id = _make_test_user(client)

    profile = client.get("/api/v1/profile", headers=auth(token))
    assert profile.status_code == 200
    assert profile.json() == {
        "id": user_id,
        "email": None,
        "display_name": None,
        "preferred_language": "en",
    }

    updated = client.patch(
        "/api/v1/profile",
        headers=auth(token),
        json={"display_name": "  Nyaya User  ", "preferred_language": "te"},
    )
    assert updated.status_code == 200
    assert updated.json()["display_name"] == "Nyaya User"
    assert updated.json()["preferred_language"] == "te"

    forbidden_field = client.patch(
        "/api/v1/profile",
        headers=auth(token),
        json={"email": "changed@example.invalid"},
    )
    assert forbidden_field.status_code == 422


def create_upload_consent(client: TestClient, token: str) -> str:
    response = client.post(
        "/api/v1/consents",
        headers=auth(token),
        json={"purpose": "document_upload", "scope": "upload_and_store"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_processing_consent(client: TestClient, token: str) -> str:
    response = client.post(
        "/api/v1/consents",
        headers=auth(token),
        json={"purpose": "document_processing", "scope": "extract_text"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def make_pdf(*page_texts: str) -> bytes:
    document = fitz.open()
    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
    return document.tobytes()


def upload_pdf_content(
    client: TestClient,
    token: str,
    consent_id: str,
    content: bytes,
    matter_id: str | None = None,
):
    return client.post(
        "/api/v1/documents/upload",
        params={"matter_id": matter_id} if matter_id else None,
        headers={
            **auth(token),
            "X-Document-Filename": "sample.pdf",
            "X-Document-Processing-Consent": consent_id,
            "Content-Type": "application/pdf",
        },
        content=content,
    )


def add_test_source(client: TestClient, text: str) -> str:
    store = client.app.state.store
    source_id = str(uuid4())
    chunk_id = str(uuid4())
    now = datetime.now(UTC).isoformat()
    store.insert_row(
        "legal_sources",
        {
            "id": source_id,
            "title": "Synthetic test fixture (not a legal source)",
            "authority": "Test fixture",
            "url": "https://fixture.gov.in/test-only",
            "jurisdiction": "India",
            "document_type": "test fixture",
            "publication_date": None,
            "effective_date": None,
            "last_verified_at": now,
            "version": "fixture-v1",
            "ingested_at": now,
            "status": "verified",
        },
    )
    store.insert_row(
        "legal_chunks",
        {
            "id": chunk_id,
            "source_id": source_id,
            "text": text,
            "page_or_section": "fixture section",
            "embedding": json.dumps(LocalHashEmbeddings().embed(text)),
            "version": "fixture-v1",
            "chunk_index": 0,
            "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        },
    )
    return source_id


def upload_pdf(client: TestClient, token: str, consent_id: str):
    return client.post(
        "/api/v1/documents/upload",
        headers={
            **auth(token),
            "X-Document-Filename": "sample.pdf",
            "X-Document-Processing-Consent": consent_id,
            "Content-Type": "application/pdf",
        },
        content=b"%PDF-1.7\nfictional test content\n",
    )


def test_health_and_openapi_are_available(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    assert schema.json()["info"]["title"] == "NyayaMitra API"
    assert "/api/v1/matters" in schema.json()["paths"]
    assert "/api/v1/documents/{document_id}/content" in schema.json()["paths"]
    upload_parameters = schema.json()["paths"]["/api/v1/documents/upload"]["post"]["parameters"]
    assert any(
        parameter["name"] == "X-Document-Filename" and parameter["in"] == "header"
        for parameter in upload_parameters
    )
    assert not any(parameter["name"] == "filename" for parameter in upload_parameters)


def test_protected_endpoints_require_a_valid_bearer_token(client: TestClient) -> None:
    assert client.get("/api/v1/matters").status_code == 401
    assert (
        client.get(
            "/api/v1/matters",
            headers={"Authorization": "Bearer not-a-valid-token"},
        ).status_code
        == 401
    )


def test_chat_fails_closed_without_sources_and_asks_for_jurisdiction(
    client: TestClient,
) -> None:
    token, _ = _make_test_user(client)

    missing_location = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={"question": "How do I file a consumer complaint?", "language": "en"},
    )
    assert missing_location.status_code == 200
    assert missing_location.json()["needs_more_information"] is True
    assert missing_location.json()["sources"] == []

    no_source = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={
            "question": "Explain a general legal process",
            "language": "en",
            "jurisdiction": "Andhra Pradesh",
        },
    )
    assert no_source.status_code == 200
    assert no_source.json()["verification_status"] == "needs_verification"
    assert no_source.json()["sources"] == []
    assert "couldn't verify" in no_source.json()["answer"]


def test_chat_quotes_retrieved_excerpt_with_its_source(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    excerpt = "This synthetic test excerpt verifies source quotation behavior."
    source_id = add_test_source(client, excerpt)

    response = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={"question": "source quotation behavior"},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["verification_status"] == "verified"
    assert excerpt in result["answer"]
    assert result["sources"][0]["id"] == source_id
    assert result["sources"][0]["provision"] == "fixture section"


def test_high_risk_chat_returns_escalation_instead_of_routine_answer(
    client: TestClient,
) -> None:
    token, _ = _make_test_user(client)
    response = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={"question": "I am in immediate danger right now", "language": "en"},
    )

    assert response.status_code == 200
    assert response.json()["safety_notice"] is True
    assert response.json()["sources"] == []
    assert "emergency service" in response.json()["answer"]


def test_chat_is_not_saved_without_explicit_opt_in(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    response = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={"question": "Explain a general process"},
    )

    assert response.status_code == 200
    assert client.get("/api/v1/conversations", headers=auth(token)).json() == []


def test_chat_persists_conversation_only_after_opt_in(client: TestClient) -> None:
    token, user_id = _make_test_user(client)
    response = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={
            "question": "Explain a general process",
            "save_conversation": True,
        },
    )

    assert response.status_code == 200
    conversations = client.get("/api/v1/conversations", headers=auth(token)).json()
    assert len(conversations) == 1
    assert conversations[0]["id"] == response.json()["conversation_id"]
    saved_messages = client.app.state.store.list_rows(
        "messages",
        {"conversation_id": response.json()["conversation_id"]},
    )
    assert len(saved_messages) == 2
    assert saved_messages[0]["content"] == "Explain a general process"
    assert saved_messages[0]["role"] == "user"
    assert saved_messages[1]["role"] == "assistant"
    assert all(
        message["source_metadata"] == "[]" or message["source_metadata"] == []
        for message in saved_messages
    )
    assert conversations[0]["user_id"] == user_id


@pytest.mark.parametrize(
    "case",
    _LEGAL_ANSWER_EVALUATION["cases"],
    ids=lambda case: case["id"],
)
def test_synthetic_legal_answer_evaluation_fails_closed(
    client: TestClient,
    case: dict[str, object],
) -> None:
    token, _ = _make_test_user(client)
    response = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={"question": case["question"], "language": case["language"]},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["verification_status"] == "needs_verification"
    assert result["sources"] == []
    assert result["safety_notice"] is case["safety_notice"]
    assert result["needs_more_information"] is case["needs_more_information"]
    if case["needs_more_information"]:
        assert result["follow_up_question"]


def test_users_cannot_read_each_others_matters_or_documents(client: TestClient) -> None:
    token_a, user_a = _make_test_user(client)
    token_b, _ = _make_test_user(client)

    created = client.post(
        "/api/v1/matters",
        headers=auth(token_a),
        json={
            "title": "Private matter",
            "category": "consumer",
            "jurisdiction_state": "Andhra Pradesh",
        },
    )
    assert created.status_code == 201
    matter_id = created.json()["id"]

    assert client.get(f"/api/v1/matters/{matter_id}", headers=auth(token_b)).status_code == 404
    assert client.get("/api/v1/matters", headers=auth(token_b)).json() == []
    assert (
        client.post(
            "/api/v1/matters",
            headers=auth(token_a),
            json={"title": "Spoofed owner", "category": "consumer", "user_id": user_a},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/tasks",
            headers=auth(token_b),
            json={"matter_id": matter_id, "title": "Not mine"},
        ).status_code
        == 404
    )

    consent_id = create_upload_consent(client, token_a)
    uploaded = upload_pdf(client, token_a, consent_id)
    assert uploaded.status_code == 201
    document_id = uploaded.json()["id"]
    assert uploaded.json()["user_id"] == user_a

    assert client.get(f"/api/v1/documents/{document_id}", headers=auth(token_b)).status_code == 404
    assert (
        client.get(
            f"/api/v1/documents/{document_id}/content",
            headers=auth(token_b),
        ).status_code
        == 404
    )
    downloaded = client.get(
        f"/api/v1/documents/{document_id}/content",
        headers=auth(token_a),
    )
    assert downloaded.status_code == 200
    assert downloaded.content == b"%PDF-1.7\nfictional test content\n"

    deleted = client.delete(f"/api/v1/documents/{document_id}", headers=auth(token_a))
    assert deleted.status_code == 204
    assert (
        client.get(
            f"/api/v1/documents/{document_id}/content",
            headers=auth(token_a),
        ).status_code
        == 404
    )


def test_matter_deletion_is_owner_scoped_and_removes_linked_data_and_files(
    client: TestClient,
) -> None:
    token_a, user_a = _make_test_user(client)
    token_b, _ = _make_test_user(client)
    headers_a = auth(token_a)
    matter = client.post(
        "/api/v1/matters",
        headers=headers_a,
        json={"title": "Fictional deletion test", "category": "consumer"},
    )
    assert matter.status_code == 201
    matter_id = matter.json()["id"]

    note = client.post(
        f"/api/v1/matters/{matter_id}/notes",
        headers=headers_a,
        json={"content": "Fictional note to delete"},
    )
    assert note.status_code == 201
    task = client.post(
        "/api/v1/tasks",
        headers=headers_a,
        json={"matter_id": matter_id, "title": "Fictional task to delete"},
    )
    assert task.status_code == 201
    conversation = client.post(
        "/api/v1/chat",
        headers=headers_a,
        json={
            "question": "Fictional question to delete",
            "matter_id": matter_id,
            "save_conversation": True,
        },
    )
    assert conversation.status_code == 200
    draft = client.post(
        "/api/v1/drafts",
        headers=headers_a,
        json={
            "template_type": "rti",
            "matter_id": matter_id,
            "fields": {"applicant_name": "Fictional user"},
        },
    )
    assert draft.status_code == 201

    consent_id = create_upload_consent(client, token_a)
    uploaded = upload_pdf_content(
        client,
        token_a,
        consent_id,
        make_pdf("Fictional user document"),
        matter_id,
    )
    assert uploaded.status_code == 201
    document = client.app.state.store.get_row(
        "documents",
        {"id": uploaded.json()["id"], "user_id": user_a},
    )
    assert document is not None
    storage_path = str(document["storage_path"])
    storage = client.app.state.storage
    assert storage.read(storage_path)

    assert client.delete(f"/api/v1/matters/{matter_id}", headers=auth(token_b)).status_code == 404
    assert storage.read(storage_path)
    deleted = client.delete(f"/api/v1/matters/{matter_id}", headers=headers_a)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/matters/{matter_id}", headers=headers_a).status_code == 404
    for table in ("matter_notes", "tasks", "conversations", "generated_drafts", "documents"):
        assert client.app.state.store.list_rows(table, {"matter_id": matter_id}) == []
    with pytest.raises(StorageObjectNotFound):
        storage.read(storage_path)


def test_document_upload_requires_owned_active_consent(client: TestClient) -> None:
    token_a, _ = _make_test_user(client)
    token_b, _ = _make_test_user(client)
    consent_id = create_upload_consent(client, token_a)

    assert upload_pdf(client, token_b, consent_id).status_code == 403
    consent_response = client.post(
        "/api/v1/consents",
        headers=auth(token_a),
        json={"purpose": "document_upload", "scope": "upload_and_store"},
    )
    revoked = client.post(
        f"/api/v1/consents/{consent_response.json()['id']}/revoke",
        headers=auth(token_a),
    )
    assert revoked.status_code == 200
    assert revoked.json()["revoked_at"] is not None
    assert upload_pdf(client, token_a, revoked.json()["id"]).status_code == 403


def test_document_upload_enforces_extension_mime_signature_and_size(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    consent_id = create_upload_consent(client, token)

    def upload(filename: str, content_type: str, content: bytes):
        return client.post(
            "/api/v1/documents/upload",
            headers={
                **auth(token),
                "X-Document-Filename": filename,
                "X-Document-Processing-Consent": consent_id,
                "Content-Type": content_type,
            },
            content=content,
        )

    assert upload("payload.exe", "application/pdf", b"%PDF-1.7").status_code == 415
    assert upload("payload.pdf", "text/plain", b"%PDF-1.7").status_code == 415
    assert upload("payload.pdf", "application/pdf", b"not a PDF").status_code == 415
    oversized = b"%PDF-1.7\n" + b"x" * (1024 * 1024)
    assert upload("payload.pdf", "application/pdf", oversized).status_code == 413
    assert client.get("/api/v1/documents", headers=auth(token)).json() == []


def test_document_analysis_requires_processing_consent_and_returns_page_references(
    client: TestClient,
) -> None:
    token_a, _ = _make_test_user(client)
    token_b, _ = _make_test_user(client)
    upload_consent = create_upload_consent(client, token_a)
    uploaded = upload_pdf_content(client, token_a, upload_consent, make_pdf("page one", "page two"))
    assert uploaded.status_code == 201
    document_id = uploaded.json()["id"]

    assert (
        client.post(
            f"/api/v1/documents/{document_id}/analyze",
            headers=auth(token_a),
            json={"consent_id": upload_consent},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/documents/{document_id}/analyze",
            headers=auth(token_a),
            json={"consent_id": create_processing_consent(client, token_b)},
        ).status_code
        == 403
    )
    processing_consent = create_processing_consent(client, token_a)
    analyzed = client.post(
        f"/api/v1/documents/{document_id}/analyze",
        headers=auth(token_a),
        json={"consent_id": processing_consent},
    )

    assert analyzed.status_code == 200
    result = analyzed.json()
    assert result["status"] == "complete"
    assert result["page_count"] == 2
    assert [page["page_number"] for page in result["pages"]] == [1, 2]
    assert "page one" in result["pages"][0]["extracted_text"]
    assert "page two" in result["pages"][1]["extracted_text"]
    assert "not legal deadlines" in " ".join(result["warnings"])

    detail = client.get(f"/api/v1/documents/{document_id}", headers=auth(token_a))
    assert detail.status_code == 200
    assert detail.json()["status"] == "text_extracted"
    assert detail.json()["page_count"] == 2
    assert len(detail.json()["extracted_pages"]) == 2
    repeated = client.post(
        f"/api/v1/documents/{document_id}/analyze",
        headers=auth(token_a),
        json={"consent_id": processing_consent},
    )
    assert repeated.status_code == 200
    assert (
        len(
            client.app.state.store.list_rows(
                "document_extractions",
                {"document_id": document_id},
            )
        )
        == 2
    )
    revoked = client.post(
        f"/api/v1/consents/{processing_consent}/revoke",
        headers=auth(token_a),
    )
    assert revoked.status_code == 200
    assert (
        client.post(
            f"/api/v1/documents/{document_id}/analyze",
            headers=auth(token_a),
            json={"consent_id": processing_consent},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/documents/{document_id}/analyze",
            headers=auth(token_b),
            json={"consent_id": processing_consent},
        ).status_code
        == 404
    )


def test_image_only_pdf_is_explicitly_marked_as_needing_ocr(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    upload_consent = create_upload_consent(client, token)
    uploaded = upload_pdf_content(client, token, upload_consent, make_pdf(""))
    assert uploaded.status_code == 201
    processing_consent = create_processing_consent(client, token)

    response = client.post(
        f"/api/v1/documents/{uploaded.json()['id']}/analyze",
        headers=auth(token),
        json={"consent_id": processing_consent},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "needs_ocr"
    assert response.json()["pages"][0]["extracted_text"] == ""
    assert "OCR is not configured" in response.json()["warnings"][0]


def test_document_analysis_rejects_invalid_pdf(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    uploaded = upload_pdf(client, token, create_upload_consent(client, token))
    assert uploaded.status_code == 201
    processing_consent = create_processing_consent(client, token)

    response = client.post(
        f"/api/v1/documents/{uploaded.json()['id']}/analyze",
        headers=auth(token),
        json={"consent_id": processing_consent},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "The uploaded PDF could not be parsed."


def test_document_processing_consent_scope_must_match_purpose(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    response = client.post(
        "/api/v1/consents",
        headers=auth(token),
        json={"purpose": "document_upload", "scope": "extract_text"},
    )
    assert response.status_code == 422


def test_draft_templates_completeness_revisions_and_exports(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    headers = auth(token)
    templates = client.get("/api/v1/draft-templates?language=te", headers=headers)
    assert templates.status_code == 200
    assert {template["template_type"] for template in templates.json()} == {
        "rti",
        "consumer_grievance",
    }
    assert all(template["version"] == "1.0.0" for template in templates.json())
    assert all(template["review_status"] == "unreviewed" for template in templates.json())

    incomplete = client.post(
        "/api/v1/drafts",
        headers=headers,
        json={"template_type": "rti", "fields": {"applicant_name": "A User"}},
    )
    assert incomplete.status_code == 201
    incomplete_result = incomplete.json()
    assert incomplete_result["completeness"]["complete"] is False
    assert incomplete_result["template_version"] == "1.0.0"
    assert "review" in incomplete_result["review_status"]
    token_b, _ = _make_test_user(client)
    assert (
        client.get(
            f"/api/v1/drafts/{incomplete_result['id']}",
            headers=auth(token_b),
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/drafts/{incomplete_result['id']}/export",
            headers=auth(token_b),
            json={"format": "pdf"},
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/drafts/{incomplete_result['id']}/revisions",
            headers=auth(token_b),
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/drafts/{incomplete_result['id']}/export",
            headers=headers,
            json={"format": "pdf"},
        ).status_code
        == 422
    )

    rti_fields = {
        "applicant_name": "A User",
        "applicant_address": "Demo address",
        "public_authority": "Receiving authority",
        "information_requested": "A description of the requested records",
    }
    rti = client.put(
        f"/api/v1/drafts/{incomplete_result['id']}",
        headers=headers,
        json={"language": "en", "fields": rti_fields},
    )
    assert rti.status_code == 200
    assert rti.json()["completeness"]["complete"] is True
    assert rti.json()["content_version"] == 2
    assert "not legal advice" in rti.json()["content"].lower()

    pdf = client.post(
        f"/api/v1/drafts/{incomplete_result['id']}/export",
        headers=headers,
        json={"format": "pdf"},
    )
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF-")
    with fitz.open(stream=pdf.content, filetype="pdf") as exported_pdf:
        assert "requested records" in exported_pdf[0].get_text()

    consumer_fields = {
        "applicant_name": "Demo User",
        "applicant_address": "Demo address",
        "recipient": "Example recipient",
        "product_service": "Example service",
        "issue_summary": "A user-provided account of what happened",
        "desired_response": "A response for the recipient to consider",
    }
    consumer = client.post(
        "/api/v1/drafts",
        headers=headers,
        json={
            "template_type": "consumer_grievance",
            "language": "te",
            "fields": consumer_fields,
        },
    )
    assert consumer.status_code == 201
    assert consumer.json()["completeness"]["complete"] is True
    docx = client.post(
        f"/api/v1/drafts/{consumer.json()['id']}/export",
        headers=headers,
        json={"format": "docx"},
    )
    assert docx.status_code == 200
    assert docx.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    exported_docx = WordDocument(BytesIO(docx.content))
    assert any("వినియోగదారు ఫిర్యాదు" in paragraph.text for paragraph in exported_docx.paragraphs)

    revisions = client.get(
        f"/api/v1/drafts/{incomplete_result['id']}/revisions",
        headers=headers,
    )
    assert revisions.status_code == 200
    assert [revision["content_version"] for revision in revisions.json()] == [2, 1]
    deleted = client.delete(f"/api/v1/drafts/{consumer.json()['id']}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/drafts/{consumer.json()['id']}", headers=headers).status_code == 404
    assert (
        client.get(
            f"/api/v1/drafts/{consumer.json()['id']}/revisions",
            headers=headers,
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/drafts/{incomplete_result['id']}",
            headers=auth(_make_test_user(client)[0]),
        ).status_code
        == 404
    )


def test_draft_rejects_unknown_fields_and_telugu_pdf_without_font(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    response = client.post(
        "/api/v1/drafts",
        headers=auth(token),
        json={"template_type": "rti", "fields": {"invented": "value"}},
    )
    assert response.status_code == 422

    complete = client.post(
        "/api/v1/drafts",
        headers=auth(token),
        json={
            "template_type": "rti",
            "language": "te",
            "fields": {
                "applicant_name": "పేరు",
                "applicant_address": "చిరునామా",
                "public_authority": "శాఖ",
                "information_requested": "సమాచారం",
            },
        },
    )
    assert complete.status_code == 201
    response = client.post(
        f"/api/v1/drafts/{complete.json()['id']}/export",
        headers=auth(token),
        json={"format": "pdf"},
    )
    assert response.status_code == 422


def test_document_storage_path_must_match_owner_and_document(
    client: TestClient,
) -> None:
    token_a, _ = _make_test_user(client)
    _, user_b = _make_test_user(client)
    consent_id = create_upload_consent(client, token_a)
    uploaded = upload_pdf(client, token_a, consent_id)
    assert uploaded.status_code == 201
    document_id = uploaded.json()["id"]

    client.app.state.store.update_rows(
        "documents",
        {"id": document_id},
        {"storage_path": f"{user_b}/{document_id}/other-user.pdf"},
    )

    assert (
        client.get(
            f"/api/v1/documents/{document_id}/content",
            headers=auth(token_a),
        ).status_code
        == 500
    )


def test_audit_events_exclude_request_content(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    secret_text = "private user question that must not be logged"
    response = client.post(
        "/api/v1/chat",
        headers=auth(token),
        json={"question": secret_text, "language": "en"},
    )
    assert response.status_code == 200
    events = client.app.state.store.list_rows("audit_events", {})
    assert any(event["action"] == "POST /chat" for event in events)
    assert all(secret_text not in str(event) for event in events)
    assert client.app.state.store.list_rows("conversations", {}) == []


def test_rate_limit_returns_retry_after(tmp_path: Path) -> None:
    application: FastAPI = create_app(
        build_settings(tmp_path, rate_limit=2),
        store=SQLiteStore(tmp_path / "limited.sqlite3"),
        storage=LocalStorageAdapter(tmp_path / "limited-files"),
    )
    with TestClient(application) as limited_client:
        limited_client.app.state.verifier = StaticTokenVerifier()
        token, _ = _make_test_user(limited_client)
        assert limited_client.get("/api/v1/matters", headers=auth(token)).status_code == 200
        assert limited_client.get("/api/v1/matters", headers=auth(token)).status_code == 200
        response = limited_client.get("/api/v1/matters", headers=auth(token))
        assert response.status_code == 429
        assert int(response.headers["Retry-After"]) > 0


def test_unverified_sources_and_directory_entries_are_not_exposed(client: TestClient) -> None:
    token, _ = _make_test_user(client)
    store = client.app.state.store
    source_id = "00000000-0000-0000-0000-000000000001"
    store.insert_row(
        "legal_sources",
        {
            "id": source_id,
            "title": "Unverified source",
            "authority": "Unknown",
            "url": "https://example.invalid",
            "jurisdiction": None,
            "document_type": None,
            "publication_date": None,
            "effective_date": None,
            "last_verified_at": None,
            "version": None,
            "status": "unverified",
        },
    )
    store.insert_row(
        "directory_entries",
        {
            "id": "00000000-0000-0000-0000-000000000002",
            "institution_type": "demo",
            "name": "Unverified entry",
            "jurisdiction_state": "Andhra Pradesh",
            "jurisdiction_district": None,
            "address": None,
            "phone": None,
            "official_url": None,
            "verified_at": None,
            "source_url": None,
        },
    )

    assert (
        client.get(
            f"/api/v1/sources/{source_id}",
            headers=auth(token),
        ).status_code
        == 404
    )
    assert client.get("/api/v1/legal-aid").json() == []


def test_demo_auth_endpoint_is_removed(client: TestClient) -> None:
    assert client.post("/api/v1/auth/demo").status_code == 404


def test_rate_limit_capacity_recovers_after_a_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    moments = iter([60.0, 60.1, 120.0])
    monkeypatch.setattr("app.core.rate_limit.time.monotonic", lambda: next(moments))
    limiter = FixedWindowRateLimiter(limit=1, max_clients=1)

    assert limiter.check("first")[0] is True
    assert limiter.check("second")[0] is False
    assert limiter.check("second")[0] is True


def test_storage_adapter_rejects_paths_outside_its_root(tmp_path: Path) -> None:
    storage = LocalStorageAdapter(tmp_path / "private")
    with pytest.raises(StorageError, match="Invalid storage path"):
        storage.read("../outside.txt")
    storage.close()


def test_configuration_requires_supabase_keys_even_when_demo_flag_is_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_DEMO_MODE", "true")
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("NEXT_PUBLIC_SUPABASE_ANON_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(ValueError, match="SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY"):
        Settings.from_env()


def test_workspace_tasks_notes_conversations_and_drafts_are_owner_scoped(
    client: TestClient,
) -> None:
    token_a, _ = _make_test_user(client)
    token_b, _ = _make_test_user(client)
    headers_a = auth(token_a)
    headers_b = auth(token_b)
    matter = client.post(
        "/api/v1/matters",
        headers=headers_a,
        json={
            "title": "Fictional consumer matter",
            "category": "consumer",
            "issue_summary": "Fictional user-provided summary",
        },
    )
    assert matter.status_code == 201
    matter_id = matter.json()["id"]

    task = client.post(
        "/api/v1/tasks",
        headers=headers_a,
        json={"matter_id": matter_id, "title": "Review the prepared outline"},
    )
    assert task.status_code == 201
    task_id = task.json()["id"]
    updated_task = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=headers_a,
        json={
            "status": "in_progress",
            "notes": "User note for the fictional demo",
            "reference_number": "DEMO-REFERENCE",
        },
    )
    assert updated_task.status_code == 200
    assert updated_task.json()["status"] == "in_progress"
    assert updated_task.json()["notes"] == "User note for the fictional demo"
    assert updated_task.json()["reference_number"] == "DEMO-REFERENCE"
    assert (
        client.get(
            f"/api/v1/tasks?matter_id={matter_id}",
            headers=headers_a,
        ).json()[0]["id"]
        == task_id
    )
    assert (
        client.get(
            f"/api/v1/tasks?matter_id={matter_id}",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/tasks/{task_id}",
            headers=headers_b,
            json={"status": "completed"},
        ).status_code
        == 404
    )

    note = client.post(
        f"/api/v1/matters/{matter_id}/notes",
        headers=headers_a,
        json={"content": "A private fictional matter note"},
    )
    assert note.status_code == 201
    note_id = note.json()["id"]
    assert (
        client.get(
            f"/api/v1/matters/{matter_id}/notes",
            headers=headers_a,
        ).json()[0]["content"]
        == "A private fictional matter note"
    )
    assert (
        client.get(
            f"/api/v1/matters/{matter_id}/notes",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/matters/{matter_id}/notes/{note_id}",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/matters/{matter_id}/notes/{note_id}",
            headers=headers_a,
        ).status_code
        == 204
    )

    chat = client.post(
        "/api/v1/chat",
        headers=headers_a,
        json={
            "question": "Fictional question for the workspace",
            "matter_id": matter_id,
            "save_conversation": True,
        },
    )
    assert chat.status_code == 200
    conversation_id = chat.json()["conversation_id"]
    assert (
        client.get(
            f"/api/v1/conversations?matter_id={matter_id}",
            headers=headers_a,
        ).json()[0]["id"]
        == conversation_id
    )
    messages = client.get(
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers_a,
    )
    assert messages.status_code == 200
    assert [message["role"] for message in messages.json()] == ["user", "assistant"]
    assert (
        client.get(
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/conversations/{conversation_id}",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/conversations/{conversation_id}",
            headers=headers_a,
        ).status_code
        == 204
    )

    draft = client.post(
        "/api/v1/drafts",
        headers=headers_a,
        json={
            "template_type": "rti",
            "matter_id": matter_id,
            "fields": {"applicant_name": "Fictional User"},
        },
    )
    assert draft.status_code == 201
    assert (
        client.get(
            f"/api/v1/drafts?matter_id={matter_id}",
            headers=headers_a,
        ).json()[0]["id"]
        == draft.json()["id"]
    )
    assert (
        client.get(
            f"/api/v1/drafts?matter_id={matter_id}",
            headers=headers_b,
        ).status_code
        == 404
    )

    exported = client.get(f"/api/v1/matters/{matter_id}/export", headers=headers_a)
    assert exported.status_code == 200
    assert exported.headers["content-type"] == "application/json"
    export_body = exported.json()
    assert export_body["matter"]["id"] == matter_id
    assert export_body["tasks"][0]["reference_number"] == "DEMO-REFERENCE"
    assert export_body["drafts"][0]["id"] == draft.json()["id"]
    assert all("storage_path" not in document for document in export_body["documents"])
    assert (
        client.get(
            f"/api/v1/matters/{matter_id}/export",
            headers=headers_b,
        ).status_code
        == 404
    )

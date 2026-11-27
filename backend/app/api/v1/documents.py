from __future__ import annotations

import hashlib
import sqlite3
from datetime import UTC, datetime
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Literal
from urllib.parse import quote
from uuid import UUID, uuid4

import fitz
from fastapi import APIRouter, Header, HTTPException, Query, Request, Response, status

from app.adapters.storage import StorageObjectNotFound
from app.api.v1.dependencies import (
    CurrentPrincipal,
    SettingsDependency,
    StorageDependency,
    StoreDependency,
)
from app.core.database import StoreError
from app.models.schemas import (
    DocumentAnalysisRequest,
    DocumentAnalysisResponse,
    DocumentDetailResponse,
    DocumentResponse,
    ExtractedPage,
)

router = APIRouter(prefix="/documents", tags=["documents"])

_MIME_TYPES = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "txt": "text/plain",
}
_MAX_PDF_PAGES = 300
_MAX_EXTRACTED_CHARACTERS = 500_000


def _safe_filename(filename: str) -> str:
    filename = filename.replace("\\", "/")
    safe_name = PureWindowsPath(filename).name
    safe_name = PurePosixPath(safe_name).name.strip()
    if safe_name in {"", ".", ".."} or len(safe_name) > 180:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid filename",
        )
    return safe_name


def _validate_signature(extension: str, content: bytes) -> None:
    signatures = {
        "pdf": content.startswith(b"%PDF-"),
        "png": content.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpg": content.startswith(b"\xff\xd8\xff"),
        "jpeg": content.startswith(b"\xff\xd8\xff"),
        "txt": b"\x00" not in content,
    }
    if not signatures.get(extension, False):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File content does not match the declared file type",
        )


def _owned_document(
    document_id: UUID,
    user_id: UUID,
    store: StoreDependency,
) -> dict[str, object]:
    row = store.get_row(
        "documents",
        {"id": str(document_id), "user_id": str(user_id)},
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    storage_path = str(row.get("storage_path", ""))
    path_parts = PurePosixPath(storage_path).parts
    if (
        len(path_parts) != 3
        or path_parts[0] != str(user_id)
        or path_parts[1] != str(document_id)
        or any(part in {"", ".", ".."} for part in path_parts)
        or "\\" in storage_path
    ):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stored document metadata is invalid",
        )
    return row


def _document_response(row: dict[str, object]) -> DocumentResponse:
    return DocumentResponse.model_validate(
        {key: value for key, value in row.items() if key != "storage_path"}
    )


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    principal: CurrentPrincipal,
    store: StoreDependency,
    matter_id: UUID | None = None,
) -> list[DocumentResponse]:
    filters = {"user_id": str(principal.user_id)}
    if matter_id is not None:
        if (
            store.get_row(
                "matters",
                {"id": str(matter_id), "user_id": str(principal.user_id)},
            )
            is None
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
        filters["matter_id"] = str(matter_id)
    rows = store.list_rows("documents", filters, order_by="-uploaded_at")
    return [_document_response(row) for row in rows]


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                media_type: {"schema": {"type": "string", "format": "binary"}}
                for media_type in _MIME_TYPES.values()
            },
        }
    },
)
async def upload_document(
    request: Request,
    filename: Annotated[str, Header(min_length=1, max_length=255, alias="X-Document-Filename")],
    consent_id: Annotated[UUID, Header(alias="X-Document-Processing-Consent")],
    principal: CurrentPrincipal,
    settings: SettingsDependency,
    store: StoreDependency,
    storage: StorageDependency,
    matter_id: Annotated[UUID | None, Query()] = None,
) -> DocumentResponse:
    safe_name = _safe_filename(filename)
    extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if extension not in settings.allowed_upload_types or extension not in _MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="This file type is not allowed",
        )

    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    expected_type = _MIME_TYPES[extension]
    if content_type != expected_type:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Content-Type does not match the file extension",
        )

    consent = store.get_row(
        "consents",
        {
            "id": str(consent_id),
            "user_id": str(principal.user_id),
            "purpose": "document_upload",
            "scope": "upload_and_store",
        },
    )
    if consent is None or consent["revoked_at"] is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Active document upload consent is required",
        )

    if (
        matter_id is not None
        and store.get_row(
            "matters",
            {"id": str(matter_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            declared_length = int(content_length)
        except ValueError as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Content-Length",
            ) from error
        if declared_length < 0 or declared_length > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File is too large",
            )
    chunks: list[bytes] = []
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File is too large",
            )
        chunks.append(chunk)
    content = b"".join(chunks)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="File is empty",
        )
    _validate_signature(extension, content)

    document_id = uuid4()
    storage_path = storage.save(
        principal.user_id,
        document_id,
        safe_name,
        expected_type,
        content,
        principal.access_token,
    )
    now = datetime.now(UTC).isoformat()
    try:
        row = store.insert_row(
            "documents",
            {
                "id": str(document_id),
                "user_id": str(principal.user_id),
                "matter_id": str(matter_id) if matter_id else None,
                "storage_path": storage_path,
                "filename": safe_name,
                "mime_type": expected_type,
                "checksum": hashlib.sha256(content).hexdigest(),
                "status": "uploaded",
                "uploaded_at": now,
            },
        )
    except (StoreError, sqlite3.Error):
        storage.delete(storage_path, principal.access_token)
        raise
    return _document_response(row)


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> DocumentDetailResponse:
    row = _owned_document(document_id, principal.user_id, store)
    extractions = store.list_rows(
        "document_extractions",
        {"document_id": str(document_id)},
        order_by="page_number",
        limit=_MAX_PDF_PAGES,
    )
    pages = [
        ExtractedPage.model_validate(
            {
                "page_number": extraction["page_number"],
                "extracted_text": extraction["extracted_text"],
                "confidence": extraction["confidence"],
                "extraction_version": extraction["extraction_version"],
            }
        )
        for extraction in extractions
    ]
    return DocumentDetailResponse.model_validate(
        {
            **_document_response(row).model_dump(),
            "page_count": len(pages) if pages else None,
            "extracted_pages": pages,
        }
    )


@router.get("/{document_id}/content")
def download_document(
    document_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
    storage: StorageDependency,
) -> Response:
    row = _owned_document(document_id, principal.user_id, store)
    try:
        content = storage.read(str(row["storage_path"]), principal.access_token)
    except StorageObjectNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document content not found",
        ) from error
    filename = quote(str(row["filename"]), safe="")
    return Response(
        content=content,
        media_type=str(row["mime_type"]),
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/{document_id}/analyze",
    response_model=DocumentAnalysisResponse,
)
def analyze_document(
    document_id: UUID,
    payload: DocumentAnalysisRequest,
    principal: CurrentPrincipal,
    store: StoreDependency,
    storage: StorageDependency,
) -> DocumentAnalysisResponse:
    row = _owned_document(document_id, principal.user_id, store)
    if row["mime_type"] != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Text extraction is currently available for PDF documents only.",
        )

    consent = store.get_row(
        "consents",
        {
            "id": str(payload.consent_id),
            "user_id": str(principal.user_id),
            "purpose": "document_processing",
            "scope": "extract_text",
        },
    )
    if consent is None or consent["revoked_at"] is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Active document-processing consent is required.",
        )

    try:
        content = storage.read(str(row["storage_path"]), principal.access_token)
    except StorageObjectNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document content not found",
        ) from error

    try:
        document = fitz.open(stream=content, filetype="pdf")
    except (fitz.FileDataError, fitz.EmptyFileError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The uploaded PDF could not be parsed.",
        ) from error

    with document:
        if document.is_encrypted:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Password-protected PDFs cannot be processed.",
            )
        page_count = document.page_count
        if page_count == 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="The PDF contains no pages.",
            )
        if page_count > _MAX_PDF_PAGES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"PDFs are limited to {_MAX_PDF_PAGES} pages for text extraction.",
            )

        extraction_version = f"pymupdf/{fitz.VersionBind}"
        pages: list[ExtractedPage] = []
        remaining_characters = _MAX_EXTRACTED_CHARACTERS
        was_truncated = False
        for page_number, page in enumerate(document, start=1):
            try:
                page_text = page.get_text("text", sort=True).strip()
            except (RuntimeError, ValueError) as error:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="A PDF page could not be read.",
                ) from error
            if len(page_text) > remaining_characters:
                page_text = page_text[:remaining_characters]
                was_truncated = True
            remaining_characters -= len(page_text)
            pages.append(
                ExtractedPage(
                    page_number=page_number,
                    extracted_text=page_text,
                    extraction_version=extraction_version,
                )
            )

    has_text = any(page.extracted_text for page in pages)
    has_blank_page = any(not page.extracted_text for page in pages)
    if not has_text:
        analysis_status: Literal["complete", "partial", "needs_ocr"] = "needs_ocr"
        document_status = "needs_ocr"
        warnings = (
            ["ఎంపిక చేయగలిగే పాఠ్యం కనబడలేదు. OCR అమర్చలేదు; ఈ PDF చిత్రాల రూపంలో ఉండవచ్చు."]
            if payload.language == "te"
            else [
                "No selectable text was found. OCR is not configured; this PDF may be image-only."
            ]
        )
    elif has_blank_page or was_truncated:
        analysis_status = "partial"
        document_status = "partial_extraction"
        warnings = (
            ["కొన్ని పేజీలకు OCR లేదా అసలు పత్రంతో పోల్చి పరిశీలన అవసరం కావచ్చు. తీసిన పాఠ్యం అసంపూర్ణంగా ఉండవచ్చు."]
            if payload.language == "te"
            else [
                "Some pages may need OCR or review against the original. "
                "Extracted text may be incomplete."
            ]
        )
    else:
        analysis_status = "complete"
        document_status = "text_extracted"
        warnings = []
    warnings.append(
        "తీసిన తేదీలు న్యాయ గడువులు కావు. పాఠ్యాన్ని అసలు పత్రంతో పోల్చి నిర్ధారించండి."
        if payload.language == "te"
        else (
            "Extracted dates are not legal deadlines. "
            "Verify all text against the original document."
        )
    )

    store.delete_rows("document_extractions", {"document_id": str(document_id)})
    for page in pages:
        store.insert_row(
            "document_extractions",
            {
                "id": str(uuid4()),
                "document_id": str(document_id),
                "page_number": page.page_number,
                "extracted_text": page.extracted_text,
                "confidence": None,
                "extraction_version": page.extraction_version,
            },
        )
    was_updated = store.update_rows(
        "documents",
        {"id": str(document_id), "user_id": str(principal.user_id)},
        {"status": document_status},
    )
    if not was_updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return DocumentAnalysisResponse(
        document_id=document_id,
        status=analysis_status,
        extracted_text="\n\n".join(page.extracted_text for page in pages if page.extracted_text),
        page_count=page_count,
        pages=pages,
        warnings=warnings,
        disclaimer=(
            "ఇది న్యాయ సలహా కాదు; సాధారణ సమాచారం మాత్రమే."
            if payload.language == "te"
            else "Information, not legal advice."
        ),
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
    storage: StorageDependency,
) -> None:
    row = _owned_document(document_id, principal.user_id, store)
    try:
        storage.delete(str(row["storage_path"]), principal.access_token)
    except StorageObjectNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document content not found",
        ) from error
    deleted = store.delete_rows(
        "documents",
        {"id": str(document_id), "user_id": str(principal.user_id)},
    )
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

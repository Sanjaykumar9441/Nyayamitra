from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4
from xml.sax.saxutils import escape

from docx import Document as WordDocument
from docx.shared import Inches, Pt
from fastapi import APIRouter, HTTPException, Response, status
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.api.v1.dependencies import CurrentPrincipal, StoreDependency
from app.models.schemas import (
    DraftCompleteness,
    DraftCreate,
    DraftExportRequest,
    DraftFieldResponse,
    DraftResponse,
    DraftRevisionResponse,
    DraftTemplateResponse,
    DraftUpdate,
    TriageAnswerRequest,
    TriageRequest,
    TriageResponse,
)
from app.templates.catalog import (
    TEMPLATES,
    DraftTemplate,
    Language,
    get_completeness,
    normalize_fields,
    render_draft,
)

router = APIRouter(tags=["phase 4 documents"])


def _not_ready(phase: int, feature: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail={
            "code": "phase_not_implemented",
            "phase": phase,
            "message": f"{feature} is not enabled yet.",
        },
    )


def _json_value(value: object, default: Any) -> Any:
    if value is None:
        return default
    if isinstance(value, str):
        return json.loads(value)
    return value


def _draft_response(row: dict[str, Any]) -> DraftResponse:
    normalized = dict(row)
    normalized["fields"] = _json_value(normalized.get("fields"), {})
    normalized["completeness"] = _json_value(normalized.pop("completeness_report", None), {})
    return DraftResponse.model_validate(normalized)


def _revision_response(row: dict[str, Any]) -> DraftRevisionResponse:
    normalized = dict(row)
    normalized.pop("user_id", None)
    normalized["fields"] = _json_value(normalized.get("fields"), {})
    normalized["completeness"] = _json_value(normalized.pop("completeness_report", None), {})
    return DraftRevisionResponse.model_validate(normalized)


def _template_response(template: DraftTemplate, language: Language) -> DraftTemplateResponse:
    return DraftTemplateResponse(
        template_type=template.template_type,
        version=template.version,
        jurisdiction=template.jurisdiction,
        language=language,
        title=template.titles[language],
        description=template.descriptions[language],
        fields=[
            DraftFieldResponse(
                key=field.key,
                label=field.labels[language],
                required=field.required,
                help_text=field.help_texts[language],
            )
            for field in template.fields
        ],
        warnings=list(template.warnings[language]),
    )


def _validated_fields(template: DraftTemplate, fields: dict[str, str]) -> dict[str, str]:
    try:
        return normalize_fields(template, fields)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error


def _make_completeness(
    template: DraftTemplate,
    language: Language,
    fields: dict[str, str],
) -> dict[str, object]:
    return get_completeness(template, language, fields)


def _save_revision(
    store: StoreDependency,
    *,
    draft_id: UUID,
    user_id: UUID,
    content_version: int,
    fields: dict[str, str],
    content: str,
    completeness: dict[str, object],
    created_at: str,
) -> None:
    store.insert_row(
        "draft_revisions",
        {
            "id": str(uuid4()),
            "draft_id": str(draft_id),
            "user_id": str(user_id),
            "content_version": content_version,
            "fields": fields,
            "content": content,
            "completeness_report": completeness,
            "created_at": created_at,
        },
    )


@router.get("/draft-templates", response_model=list[DraftTemplateResponse])
def list_draft_templates(
    principal: CurrentPrincipal,
    language: Language = "en",
) -> list[DraftTemplateResponse]:
    del principal
    return [_template_response(template, language) for template in TEMPLATES.values()]


@router.post("/triage", response_model=TriageResponse, status_code=status.HTTP_501_NOT_IMPLEMENTED)
def start_triage(
    payload: TriageRequest,
    principal: CurrentPrincipal,
) -> None:
    del payload, principal
    raise _not_ready(3, "Guided legal triage")


@router.post(
    "/triage/{triage_id}/answers",
    response_model=TriageResponse,
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
def answer_triage(
    triage_id: UUID,
    payload: TriageAnswerRequest,
    principal: CurrentPrincipal,
) -> None:
    del triage_id, payload, principal
    raise _not_ready(3, "Guided legal triage")


@router.post("/drafts", response_model=DraftResponse, status_code=status.HTTP_201_CREATED)
def create_draft(
    payload: DraftCreate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> DraftResponse:
    if (
        payload.matter_id is not None
        and store.get_row(
            "matters",
            {"id": str(payload.matter_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")

    template = TEMPLATES[payload.template_type]
    fields = _validated_fields(template, payload.fields)
    completeness = _make_completeness(template, payload.language, fields)
    content = render_draft(template, payload.language, fields)
    now = datetime.now(UTC).isoformat()
    draft_id = uuid4()
    row = store.insert_row(
        "generated_drafts",
        {
            "id": str(draft_id),
            "user_id": str(principal.user_id),
            "matter_id": str(payload.matter_id) if payload.matter_id else None,
            "template_type": payload.template_type,
            "language": payload.language,
            "content": content,
            "fields": fields,
            "template_version": template.version,
            "jurisdiction": template.jurisdiction,
            "completeness_report": completeness,
            "content_version": 1,
            "review_status": "draft_review_required",
            "created_at": now,
            "updated_at": now,
        },
    )
    _save_revision(
        store,
        draft_id=draft_id,
        user_id=principal.user_id,
        content_version=1,
        fields=fields,
        content=content,
        completeness=completeness,
        created_at=now,
    )
    return _draft_response(row)


@router.get("/drafts/{draft_id}", response_model=DraftResponse)
def get_draft(
    draft_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> DraftResponse:
    row = store.get_row(
        "generated_drafts",
        {"id": str(draft_id), "user_id": str(principal.user_id)},
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")
    return _draft_response(row)


@router.get("/drafts", response_model=list[DraftResponse])
def list_drafts(
    principal: CurrentPrincipal,
    store: StoreDependency,
    matter_id: UUID | None = None,
) -> list[DraftResponse]:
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
    rows = store.list_rows("generated_drafts", filters, order_by="-updated_at")
    return [_draft_response(row) for row in rows]


@router.put("/drafts/{draft_id}", response_model=DraftResponse)
def update_draft(
    draft_id: UUID,
    payload: DraftUpdate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> DraftResponse:
    filters = {"id": str(draft_id), "user_id": str(principal.user_id)}
    row = store.get_row("generated_drafts", filters)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")

    template = TEMPLATES[row["template_type"]]
    fields = _validated_fields(template, payload.fields)
    completeness = _make_completeness(template, payload.language, fields)
    content = render_draft(template, payload.language, fields)
    content_version = int(row["content_version"]) + 1
    now = datetime.now(UTC).isoformat()
    was_updated = store.update_rows(
        "generated_drafts",
        filters,
        {
            "language": payload.language,
            "content": content,
            "fields": fields,
            "completeness_report": completeness,
            "content_version": content_version,
            "updated_at": now,
        },
    )
    if not was_updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")
    _save_revision(
        store,
        draft_id=draft_id,
        user_id=principal.user_id,
        content_version=content_version,
        fields=fields,
        content=content,
        completeness=completeness,
        created_at=now,
    )
    updated_row = store.get_row("generated_drafts", filters)
    if updated_row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")
    return _draft_response(updated_row)


@router.get("/drafts/{draft_id}/revisions", response_model=list[DraftRevisionResponse])
def list_draft_revisions(
    draft_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> list[DraftRevisionResponse]:
    if (
        store.get_row(
            "generated_drafts",
            {"id": str(draft_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")
    revisions = store.list_rows(
        "draft_revisions",
        {"draft_id": str(draft_id), "user_id": str(principal.user_id)},
        order_by="-content_version",
    )
    return [_revision_response(revision) for revision in revisions]


@router.delete("/drafts/{draft_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_draft(
    draft_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> None:
    deleted = store.delete_rows(
        "generated_drafts",
        {"id": str(draft_id), "user_id": str(principal.user_id)},
    )
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")


def _register_telugu_font() -> str:
    environment_font = os.getenv("NYAYAMITRA_TELUGU_FONT")
    candidates = [
        Path(environment_font) if environment_font else None,
        Path(__file__).resolve().parents[2] / "templates" / "assets" / "NotoSansTelugu-Regular.ttf",
        Path("C:/Windows/Fonts/gautami.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansTeluguUI-Regular.ttf"),
    ]
    for candidate in candidates:
        if candidate is not None and candidate.is_file():
            pdfmetrics.registerFont(TTFont("NyayaMitraTelugu", str(candidate)))
            return "NyayaMitraTelugu"
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=(
            "Telugu PDF export needs a Telugu TrueType font. Use DOCX export or configure "
            "NYAYAMITRA_TELUGU_FONT."
        ),
    )


def _create_pdf(content: str, language: str) -> bytes:
    contains_telugu = any("\u0c00" <= character <= "\u0c7f" for character in content)
    if language == "te" or contains_telugu:
        font_name = _register_telugu_font()
    elif any(ord(character) > 255 for character in content):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "This PDF exporter cannot reliably render the script in this draft. "
                "Use DOCX export."
            ),
        )
    else:
        font_name = "Helvetica"
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=22 * mm,
        leftMargin=22 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="NyayaMitra draft",
    )
    styles = getSampleStyleSheet()
    styles["Normal"].fontName = font_name
    styles["Normal"].fontSize = 10
    styles["Normal"].leading = 15
    story = []
    for line in content.splitlines():
        if line.strip():
            story.append(Paragraph(escape(line), styles["Normal"]))
        else:
            story.append(Spacer(1, 5 * mm))
    document.build(story)
    return output.getvalue()


def _create_docx(content: str, language: str) -> bytes:
    document = WordDocument()
    section = document.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    style = document.styles["Normal"]
    style.font.name = "Noto Sans Telugu" if language == "te" else "Arial"
    style.font.size = Pt(11)
    for line in content.splitlines():
        document.add_paragraph(line)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


@router.post("/drafts/{draft_id}/export")
def export_draft(
    draft_id: UUID,
    payload: DraftExportRequest,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> Response:
    row = store.get_row(
        "generated_drafts",
        {"id": str(draft_id), "user_id": str(principal.user_id)},
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")
    completeness = DraftCompleteness.model_validate(_json_value(row.get("completeness_report"), {}))
    if not completeness.complete:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "draft_incomplete",
                "message": "Complete the required fields before exporting this draft.",
                "missing_fields": completeness.missing_fields,
            },
        )
    language = str(row["language"])
    if payload.format == "pdf":
        content = _create_pdf(str(row["content"]), language)
        media_type = "application/pdf"
    else:
        content = _create_docx(str(row["content"]), language)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="draft-{draft_id}.{payload.format}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )

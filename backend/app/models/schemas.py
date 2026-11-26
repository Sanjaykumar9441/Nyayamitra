from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DemoSessionResponse(StrictModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user_id: UUID


class MatterCreate(StrictModel):
    title: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    jurisdiction_state: str | None = Field(default=None, max_length=120)
    jurisdiction_district: str | None = Field(default=None, max_length=120)
    issue_summary: str | None = Field(default=None, max_length=5000)


class MatterResponse(StrictModel):
    id: UUID
    user_id: UUID
    title: str
    category: str
    jurisdiction_state: str | None
    jurisdiction_district: str | None
    status: str
    issue_summary: str | None
    created_at: datetime
    updated_at: datetime


class ConversationResponse(StrictModel):
    id: UUID
    matter_id: UUID | None
    user_id: UUID
    language: Literal["en", "te"]
    created_at: datetime


class ConversationMessageResponse(StrictModel):
    id: UUID
    conversation_id: UUID
    role: Literal["user", "assistant"]
    content: str
    source_metadata: list[dict[str, object]] = Field(default_factory=list)
    created_at: datetime


class DocumentResponse(StrictModel):
    id: UUID
    user_id: UUID
    matter_id: UUID | None
    filename: str
    mime_type: str
    checksum: str
    status: str
    uploaded_at: datetime


class DocumentAnalysisRequest(StrictModel):
    language: Literal["en", "te"] = "en"
    consent_id: UUID


class ExtractedPage(StrictModel):
    page_number: int = Field(ge=1)
    extracted_text: str
    confidence: float | None = Field(default=None, ge=0, le=1)
    extraction_version: str


class DocumentAnalysisResponse(StrictModel):
    document_id: UUID
    status: Literal["complete", "partial", "needs_ocr", "failed"]
    extracted_text: str | None = None
    page_count: int | None = None
    pages: list[ExtractedPage] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    disclaimer: str = "Information, not legal advice."


class DocumentDetailResponse(DocumentResponse):
    page_count: int | None = None
    extracted_pages: list[ExtractedPage] = Field(default_factory=list)
    disclaimer: str = "Information, not legal advice."


class EvidenceCreate(StrictModel):
    document_id: UUID | None = None
    event_date: date | None = None
    description: str = Field(min_length=1, max_length=5000)


class EvidenceResponse(StrictModel):
    id: UUID
    user_id: UUID
    matter_id: UUID
    document_id: UUID | None
    event_date: date | None
    description: str
    verification_status: str
    created_at: datetime


class TaskCreate(StrictModel):
    matter_id: UUID
    title: str = Field(min_length=1, max_length=240)
    due_date: date | None = None
    due_date_source: str | None = Field(default=None, max_length=500)


class TaskUpdate(StrictModel):
    status: Literal["not_started", "in_progress", "completed"] | None = None
    notes: str | None = Field(default=None, max_length=5000)
    reference_number: str | None = Field(default=None, max_length=240)

    @model_validator(mode="after")
    def require_an_update(self) -> TaskUpdate:
        if not self.model_fields_set:
            raise ValueError("At least one task field must be provided")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("Task status cannot be null")
        return self


class TaskResponse(StrictModel):
    id: UUID
    user_id: UUID
    matter_id: UUID
    title: str
    due_date: date | None
    due_date_source: str | None
    status: str
    notes: str | None = None
    reference_number: str | None = None
    created_at: datetime
    updated_at: datetime


class MatterNoteCreate(StrictModel):
    content: str = Field(min_length=1, max_length=5000)


class MatterNoteResponse(StrictModel):
    id: UUID
    user_id: UUID
    matter_id: UUID
    content: str
    created_at: datetime
    updated_at: datetime


class TimelineEventResponse(StrictModel):
    id: UUID
    user_id: UUID
    matter_id: UUID
    event_date: date | None
    title: str
    description: str
    source_document_id: UUID | None
    created_at: datetime


class ConsentCreate(StrictModel):
    purpose: Literal["document_upload", "document_processing"]
    scope: Literal["upload_and_store", "extract_text"]

    @model_validator(mode="after")
    def validate_purpose_scope(self) -> ConsentCreate:
        allowed = {
            "document_upload": "upload_and_store",
            "document_processing": "extract_text",
        }
        if allowed[self.purpose] != self.scope:
            raise ValueError("Consent purpose and scope do not match")
        return self


class ConsentResponse(StrictModel):
    id: UUID
    user_id: UUID
    purpose: str
    scope: str
    granted_at: datetime
    revoked_at: datetime | None


class ChatRequest(StrictModel):
    question: str = Field(min_length=1, max_length=8000)
    language: Literal["en", "te"] = "en"
    conversation_id: UUID | None = None
    matter_id: UUID | None = None
    jurisdiction: str | None = Field(default=None, max_length=200)
    authority: str | None = Field(default=None, max_length=300)
    as_of: date | None = None
    save_conversation: bool = False


class TriageRequest(StrictModel):
    description: str = Field(min_length=1, max_length=8000)
    language: Literal["en", "te"] = "en"
    category: str | None = Field(default=None, max_length=80)
    state: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)


class TriageAnswerRequest(StrictModel):
    question_id: str = Field(min_length=1, max_length=100)
    answer: str = Field(min_length=1, max_length=4000)


class DraftCreate(StrictModel):
    template_type: Literal["rti", "consumer_grievance"]
    language: Literal["en", "te"] = "en"
    matter_id: UUID | None = None
    fields: dict[str, str] = Field(default_factory=dict)

    @field_validator("fields")
    @classmethod
    def validate_fields_size(cls, value: dict[str, str]) -> dict[str, str]:
        _validate_draft_field_sizes(value)
        return value


class DraftUpdate(StrictModel):
    language: Literal["en", "te"]
    fields: dict[str, str]

    @field_validator("fields")
    @classmethod
    def validate_fields_size(cls, value: dict[str, str]) -> dict[str, str]:
        _validate_draft_field_sizes(value)
        return value


def _validate_draft_field_sizes(fields: dict[str, str]) -> None:
    if len(fields) > 16:
        raise ValueError("Too many draft fields")
    if any(len(value) > 5000 for value in fields.values()):
        raise ValueError("Each draft field must be 5000 characters or fewer")
    if sum(len(value) for value in fields.values()) > 20000:
        raise ValueError("Draft fields must total 20000 characters or fewer")


class DraftFieldResponse(StrictModel):
    key: str
    label: str
    required: bool
    help_text: str


class DraftTemplateResponse(StrictModel):
    template_type: Literal["rti", "consumer_grievance"]
    version: str
    jurisdiction: str
    language: Literal["en", "te"]
    title: str
    description: str
    fields: list[DraftFieldResponse]
    warnings: list[str]
    review_status: Literal["unreviewed"] = "unreviewed"


class DraftCompleteness(StrictModel):
    complete: bool
    missing_fields: list[str]
    warnings: list[str]


class DraftResponse(StrictModel):
    id: UUID
    user_id: UUID
    matter_id: UUID | None
    template_type: Literal["rti", "consumer_grievance"]
    language: Literal["en", "te"]
    content: str
    fields: dict[str, str]
    template_version: str
    jurisdiction: str
    completeness: DraftCompleteness
    content_version: int
    review_status: str
    created_at: datetime
    updated_at: datetime


class DraftRevisionResponse(StrictModel):
    id: UUID
    draft_id: UUID
    content_version: int
    fields: dict[str, str]
    content: str
    completeness: DraftCompleteness
    created_at: datetime


class DraftExportRequest(StrictModel):
    format: Literal["pdf", "docx"]


class ChatSource(StrictModel):
    id: UUID
    title: str
    authority: str
    url: str
    provision: str | None = None
    publication_date: date | None = None
    effective_date: date | None = None
    last_verified_at: datetime | None = None
    freshness_status: Literal["current", "stale"] = "current"


class ChatResponse(StrictModel):
    conversation_id: UUID
    answer: str
    verification_status: Literal["verified", "needs_verification"]
    sources: list[ChatSource]
    needs_more_information: bool = False
    follow_up_question: str | None = None
    safety_notice: bool = False
    disclaimer: str = "Information, not legal advice."


class TriageResponse(StrictModel):
    id: UUID
    category: str | None
    jurisdiction_state: str | None
    jurisdiction_district: str | None
    next_question: str | None
    disclaimer: str = "Information, not legal advice."


class LegalAidEntry(StrictModel):
    id: UUID
    institution_type: str
    name: str
    jurisdiction_state: str | None
    jurisdiction_district: str | None
    address: str | None
    phone: str | None
    official_url: str | None
    verified_at: datetime | None
    source_url: str | None


class LegalSourceResponse(StrictModel):
    id: UUID
    title: str
    authority: str
    url: str
    jurisdiction: str | None
    document_type: str | None
    publication_date: date | None
    effective_date: date | None
    last_verified_at: datetime | None
    version: str | None
    ingested_at: datetime | None
    status: str

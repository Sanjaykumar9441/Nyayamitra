from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, cast
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.api.v1.dependencies import CurrentPrincipal, StoreDependency
from app.models.schemas import (
    ConsentCreate,
    ConsentResponse,
    ConversationMessageResponse,
    ConversationResponse,
    EvidenceCreate,
    EvidenceResponse,
    LegalAidEntry,
    LegalSourceResponse,
    MatterNoteCreate,
    MatterNoteResponse,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
    TimelineEventResponse,
)
from app.services.knowledge import KnowledgeService

router = APIRouter(tags=["workspace"])


@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(
    principal: CurrentPrincipal,
    store: StoreDependency,
    matter_id: UUID | None = None,
) -> list[ConversationResponse]:
    if (
        matter_id is not None
        and store.get_row(
            "matters",
            {"id": str(matter_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    filters = {"user_id": str(principal.user_id)}
    if matter_id is not None:
        filters["matter_id"] = str(matter_id)
    rows = store.list_rows("conversations", filters, order_by="-created_at")
    return [ConversationResponse.model_validate(row) for row in rows]


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[ConversationMessageResponse],
)
def list_conversation_messages(
    conversation_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> list[ConversationMessageResponse]:
    conversation = store.get_row(
        "conversations",
        {"id": str(conversation_id), "user_id": str(principal.user_id)},
    )
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    rows = store.list_rows(
        "messages",
        {"conversation_id": str(conversation_id)},
        order_by="created_at",
    )
    messages: list[ConversationMessageResponse] = []
    for row in rows:
        source_metadata = row.get("source_metadata", [])
        if isinstance(source_metadata, str):
            source_metadata = json.loads(source_metadata)
        messages.append(
            ConversationMessageResponse.model_validate({**row, "source_metadata": source_metadata})
        )
    return messages


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> None:
    if not store.delete_rows(
        "conversations",
        {"id": str(conversation_id), "user_id": str(principal.user_id)},
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")


@router.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    principal: CurrentPrincipal,
    store: StoreDependency,
    matter_id: UUID | None = None,
) -> list[TaskResponse]:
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
    rows = store.list_rows("tasks", filters, order_by="created_at")
    return [TaskResponse.model_validate(row) for row in rows]


@router.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> TaskResponse:
    matter = store.get_row(
        "matters",
        {"id": str(payload.matter_id), "user_id": str(principal.user_id)},
    )
    if matter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    now = datetime.now(UTC).isoformat()
    row = store.insert_row(
        "tasks",
        {
            "id": str(uuid4()),
            "user_id": str(principal.user_id),
            "matter_id": str(payload.matter_id),
            "title": payload.title.strip(),
            "due_date": payload.due_date.isoformat() if payload.due_date else None,
            "due_date_source": payload.due_date_source,
            "status": "not_started",
            "notes": None,
            "reference_number": None,
            "created_at": now,
            "updated_at": now,
        },
    )
    return TaskResponse.model_validate(row)


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: UUID,
    payload: TaskUpdate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> TaskResponse:
    filters = {"id": str(task_id), "user_id": str(principal.user_id)}
    if store.get_row("tasks", filters) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    values = payload.model_dump(exclude_unset=True)
    values["updated_at"] = datetime.now(UTC).isoformat()
    if not store.update_rows("tasks", filters, values):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    row = store.get_row("tasks", filters)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskResponse.model_validate(row)


@router.get("/matters/{matter_id}/notes", response_model=list[MatterNoteResponse])
def list_matter_notes(
    matter_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> list[MatterNoteResponse]:
    if (
        store.get_row(
            "matters",
            {"id": str(matter_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    rows = store.list_rows(
        "matter_notes",
        {"matter_id": str(matter_id), "user_id": str(principal.user_id)},
        order_by="-created_at",
    )
    return [MatterNoteResponse.model_validate(row) for row in rows]


@router.post(
    "/matters/{matter_id}/notes",
    response_model=MatterNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_matter_note(
    matter_id: UUID,
    payload: MatterNoteCreate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> MatterNoteResponse:
    if (
        store.get_row(
            "matters",
            {"id": str(matter_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    now = datetime.now(UTC).isoformat()
    row = store.insert_row(
        "matter_notes",
        {
            "id": str(uuid4()),
            "user_id": str(principal.user_id),
            "matter_id": str(matter_id),
            "content": payload.content.strip(),
            "created_at": now,
            "updated_at": now,
        },
    )
    return MatterNoteResponse.model_validate(row)


@router.delete("/matters/{matter_id}/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_matter_note(
    matter_id: UUID,
    note_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> None:
    if not store.delete_rows(
        "matter_notes",
        {
            "id": str(note_id),
            "matter_id": str(matter_id),
            "user_id": str(principal.user_id),
        },
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")


@router.get(
    "/matters/{matter_id}/evidence",
    response_model=list[EvidenceResponse],
)
def list_evidence(
    matter_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> list[EvidenceResponse]:
    if (
        store.get_row(
            "matters",
            {"id": str(matter_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    rows = store.list_rows(
        "evidence_items",
        {"matter_id": str(matter_id), "user_id": str(principal.user_id)},
        order_by="-created_at",
    )
    return [EvidenceResponse.model_validate(row) for row in rows]


@router.post(
    "/matters/{matter_id}/evidence",
    response_model=EvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_evidence(
    matter_id: UUID,
    payload: EvidenceCreate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> EvidenceResponse:
    matter = store.get_row(
        "matters",
        {"id": str(matter_id), "user_id": str(principal.user_id)},
    )
    if matter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    if (
        payload.document_id is not None
        and store.get_row(
            "documents",
            {"id": str(payload.document_id), "user_id": str(principal.user_id)},
        )
        is None
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    row = store.insert_row(
        "evidence_items",
        {
            "id": str(uuid4()),
            "user_id": str(principal.user_id),
            "matter_id": str(matter_id),
            "document_id": str(payload.document_id) if payload.document_id else None,
            "event_date": payload.event_date.isoformat() if payload.event_date else None,
            "description": payload.description.strip(),
            "verification_status": "user_provided_unverified",
            "created_at": datetime.now(UTC).isoformat(),
        },
    )
    return EvidenceResponse.model_validate(row)


@router.get(
    "/matters/{matter_id}/timeline",
    response_model=list[TimelineEventResponse],
)
def get_timeline(
    matter_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> list[TimelineEventResponse]:
    matter = store.get_row(
        "matters",
        {"id": str(matter_id), "user_id": str(principal.user_id)},
    )
    if matter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    rows = store.list_rows(
        "timeline_events",
        {"matter_id": str(matter_id), "user_id": str(principal.user_id)},
        order_by="event_date",
    )
    return [TimelineEventResponse.model_validate(row) for row in rows]


@router.get("/legal-aid", response_model=list[LegalAidEntry], tags=["directory"])
def list_legal_aid(
    store: StoreDependency,
    state: Annotated[str | None, Query(max_length=120)] = None,
    district: Annotated[str | None, Query(max_length=120)] = None,
    search: Annotated[str | None, Query(max_length=120)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[LegalAidEntry]:
    rows = store.list_rows("directory_entries", {}, limit=1000)
    verified = [row for row in rows if row.get("verified_at") is not None]
    if state:
        verified = [
            row
            for row in verified
            if str(row.get("jurisdiction_state") or "").casefold() == state.casefold()
        ]
    if district:
        verified = [
            row
            for row in verified
            if str(row.get("jurisdiction_district") or "").casefold() == district.casefold()
        ]
    if search:
        term = search.casefold()
        verified = [
            row
            for row in verified
            if term in str(row.get("name") or "").casefold()
            or term in str(row.get("institution_type") or "").casefold()
        ]
    return [LegalAidEntry.model_validate(row) for row in verified[:limit]]


@router.get("/sources/{source_id}", tags=["sources"])
def get_source(
    source_id: UUID,
    request: Request,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> LegalSourceResponse:
    del principal
    row = store.get_row("legal_sources", {"id": str(source_id)})
    knowledge = cast(KnowledgeService, request.app.state.knowledge_service)
    if row is None or not knowledge.is_verified_source(row):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    return LegalSourceResponse.model_validate(row)


@router.get("/consents", response_model=list[ConsentResponse], tags=["privacy"])
def list_consents(
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> list[ConsentResponse]:
    rows = store.list_rows(
        "consents",
        {"user_id": str(principal.user_id)},
        order_by="-granted_at",
    )
    return [ConsentResponse.model_validate(row) for row in rows]


@router.post(
    "/consents",
    response_model=ConsentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["privacy"],
)
def create_consent(
    payload: ConsentCreate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> ConsentResponse:
    row = store.insert_row(
        "consents",
        {
            "id": str(uuid4()),
            "user_id": str(principal.user_id),
            "purpose": payload.purpose,
            "scope": payload.scope,
            "granted_at": datetime.now(UTC).isoformat(),
            "revoked_at": None,
        },
    )
    return ConsentResponse.model_validate(row)


@router.post(
    "/consents/{consent_id}/revoke",
    response_model=ConsentResponse,
    tags=["privacy"],
)
def revoke_consent(
    consent_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> ConsentResponse:
    filters = {"id": str(consent_id), "user_id": str(principal.user_id)}
    row = store.get_row("consents", filters)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent not found")
    if row["revoked_at"] is None:
        store.update_rows(
            "consents",
            filters,
            {"revoked_at": datetime.now(UTC).isoformat()},
        )
        row = store.get_row("consents", filters)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent not found")
    return ConsentResponse.model_validate(row)

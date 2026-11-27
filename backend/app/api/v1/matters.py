from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Response, status

from app.adapters.storage import StorageObjectNotFound
from app.api.v1.dependencies import CurrentPrincipal, StorageDependency, StoreDependency
from app.models.schemas import MatterCreate, MatterResponse

router = APIRouter(prefix="/matters", tags=["matters"])


@router.get("", response_model=list[MatterResponse])
def list_matters(
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> list[MatterResponse]:
    rows = store.list_rows(
        "matters",
        {"user_id": str(principal.user_id)},
        order_by="-updated_at",
    )
    return [MatterResponse.model_validate(row) for row in rows]


@router.post("", response_model=MatterResponse, status_code=status.HTTP_201_CREATED)
def create_matter(
    payload: MatterCreate,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> MatterResponse:
    now = datetime.now(UTC).isoformat()
    row = store.insert_row(
        "matters",
        {
            "id": str(uuid4()),
            "user_id": str(principal.user_id),
            "title": payload.title.strip(),
            "category": payload.category.strip(),
            "jurisdiction_state": payload.jurisdiction_state,
            "jurisdiction_district": payload.jurisdiction_district,
            "status": "open",
            "issue_summary": payload.issue_summary,
            "created_at": now,
            "updated_at": now,
        },
    )
    return MatterResponse.model_validate(row)


@router.get("/{matter_id}", response_model=MatterResponse)
def get_matter(
    matter_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> MatterResponse:
    row = store.get_row(
        "matters",
        {"id": str(matter_id), "user_id": str(principal.user_id)},
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    return MatterResponse.model_validate(row)


@router.delete("/{matter_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_matter(
    matter_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
    storage: StorageDependency,
) -> None:
    filters = {"id": str(matter_id), "user_id": str(principal.user_id)}
    if store.get_row("matters", filters) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")

    documents = store.list_rows(
        "documents",
        {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
    )
    for document in documents:
        try:
            storage.delete(str(document["storage_path"]), principal.access_token)
        except StorageObjectNotFound:
            pass

    if not store.delete_rows("matters", filters):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")


@router.get("/{matter_id}/export")
def export_matter(
    matter_id: UUID,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> Response:
    filters = {"id": str(matter_id), "user_id": str(principal.user_id)}
    matter = store.get_row("matters", filters)
    if matter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")

    def decode_json(value: object) -> object:
        if not isinstance(value, str):
            return value
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value

    conversations = store.list_rows(
        "conversations",
        {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
        order_by="created_at",
    )
    saved_conversations = []
    for conversation in conversations:
        messages = store.list_rows(
            "messages",
            {"conversation_id": str(conversation["id"])},
            order_by="created_at",
        )
        saved_conversations.append(
            {
                **{key: value for key, value in conversation.items() if key != "user_id"},
                "messages": [
                    {**message, "source_metadata": decode_json(message.get("source_metadata", []))}
                    for message in messages
                ],
            }
        )

    drafts = store.list_rows(
        "generated_drafts",
        {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
        order_by="-updated_at",
    )
    for draft in drafts:
        draft.pop("user_id", None)
        for key in ("fields", "completeness_report"):
            draft[key] = decode_json(draft.get(key, {}))

    documents = store.list_rows(
        "documents",
        {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
        order_by="-uploaded_at",
    )
    for document in documents:
        document.pop("user_id", None)
        document.pop("storage_path", None)

    payload = {
        "export_version": 1,
        "disclaimer": "Information, not legal advice.",
        "matter": {key: value for key, value in matter.items() if key != "user_id"},
        "conversations": saved_conversations,
        "drafts": drafts,
        "tasks": [
            {key: value for key, value in row.items() if key != "user_id"}
            for row in store.list_rows(
                "tasks",
                {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
                order_by="created_at",
            )
        ],
        "notes": [
            {key: value for key, value in row.items() if key != "user_id"}
            for row in store.list_rows(
                "matter_notes",
                {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
                order_by="created_at",
            )
        ],
        "documents": documents,
        "evidence": [
            {key: value for key, value in row.items() if key != "user_id"}
            for row in store.list_rows(
                "evidence_items",
                {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
                order_by="created_at",
            )
        ],
        "timeline": [
            {key: value for key, value in row.items() if key != "user_id"}
            for row in store.list_rows(
                "timeline_events",
                {"user_id": str(principal.user_id), "matter_id": str(matter_id)},
                order_by="event_date",
            )
        ],
    }
    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="matter-{matter_id}.json"'},
    )

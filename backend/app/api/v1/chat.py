from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Literal, cast
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, status

from app.adapters.llm import GeminiProviderError
from app.api.v1.dependencies import CurrentPrincipal, StoreDependency
from app.core.database import DataStore
from app.models.schemas import ChatRequest, ChatResponse, ChatSource
from app.services.knowledge import (
    GroundedAnswerProvider,
    KnowledgeService,
    RetrievedPassage,
    is_high_risk_question,
    requires_jurisdiction,
)

router = APIRouter(tags=["legal assistant"])

_CANNOT_VERIFY = (
    "I couldn't verify an answer from the reviewed official sources currently "
    "available. Please check with the relevant official authority or a qualified "
    "legal professional. No legal conclusion is provided."
)
_URGENT_SAFETY_NOTICE = (
    "This may be urgent. If you or someone else is in immediate danger, contact "
    "local emergency services now or move to a safer place and seek trusted human "
    "support. This assistant is not an emergency service."
)
_URGENT_SAFETY_NOTICE_TE = (
    "ఇది అత్యవసర పరిస్థితి కావచ్చు. మీరు లేదా మరెవరైనా తక్షణ ప్రమాదంలో ఉంటే, "
    "వెంటనే స్థానిక అత్యవసర సేవలను సంప్రదించండి లేదా సురక్షిత ప్రదేశానికి వెళ్లి "
    "నమ్మకమైన వ్యక్తి సహాయం పొందండి. ఈ సహాయక వ్యవస్థ అత్యవసర సేవలకు ప్రత్యామ్నాయం కాదు."
)
_JURISDICTION_QUESTION = (
    "Which state or union territory does this concern? Legal processes can vary by location."
)
_JURISDICTION_QUESTION_TE = (
    "ఈ విషయం ఏ రాష్ట్రం లేదా కేంద్రపాలిత ప్రాంతానికి సంబంధించినది? చట్టపరమైన ప్రక్రియలు ప్రాంతానుసారం మారవచ్చు."
)


def _service(request: Request) -> tuple[KnowledgeService, GroundedAnswerProvider]:
    return (
        cast(KnowledgeService, request.app.state.knowledge_service),
        cast(GroundedAnswerProvider, request.app.state.answer_provider),
    )


def _matter_jurisdiction(matter: dict[str, object] | None) -> str | None:
    if matter is None:
        return None
    state = str(matter.get("jurisdiction_state") or "").strip()
    district = str(matter.get("jurisdiction_district") or "").strip()
    return ", ".join(part for part in (district, state) if part) or None


def _to_chat_source(passage: RetrievedPassage) -> ChatSource:
    source = passage.source

    def parse_date(value: object) -> date | None:
        if isinstance(value, datetime):
            return value.date()
        if value is None:
            return None
        try:
            return date.fromisoformat(str(value)[:10])
        except ValueError:
            return None

    verified_at_raw = source.get("last_verified_at")
    verified_at: datetime | None = None
    if isinstance(verified_at_raw, datetime):
        verified_at = verified_at_raw
    elif verified_at_raw is not None:
        try:
            verified_at = datetime.fromisoformat(str(verified_at_raw).replace("Z", "+00:00"))
        except ValueError:
            verified_at = None

    stale_before = datetime.now(UTC) - timedelta(days=365)
    if verified_at is not None and verified_at.tzinfo is None:
        verified_at = verified_at.replace(tzinfo=UTC)
    freshness: Literal["current", "stale"] = (
        "stale" if verified_at is None or verified_at < stale_before else "current"
    )
    return ChatSource(
        id=UUID(str(source["id"])),
        title=str(source["title"]),
        authority=str(source["authority"]),
        url=str(source["url"]),
        provision=passage.page_or_section,
        publication_date=parse_date(source.get("publication_date")),
        effective_date=parse_date(source.get("effective_date")),
        last_verified_at=verified_at,
        freshness_status=freshness,
    )


def _persist_conversation(
    store: DataStore,
    *,
    user_id: UUID,
    conversation_id: UUID,
    matter_id: UUID | None,
    language: str,
    question: str,
    answer: str,
    sources: list[ChatSource],
    existing: dict[str, object] | None,
) -> None:
    now = datetime.now(UTC).isoformat()
    if existing is None:
        store.insert_row(
            "conversations",
            {
                "id": str(conversation_id),
                "matter_id": str(matter_id) if matter_id else None,
                "user_id": str(user_id),
                "language": language,
                "created_at": now,
            },
        )
    store.insert_row(
        "messages",
        {
            "id": str(uuid4()),
            "conversation_id": str(conversation_id),
            "role": "user",
            "content": question,
            "source_metadata": [],
            "created_at": now,
        },
    )
    store.insert_row(
        "messages",
        {
            "id": str(uuid4()),
            "conversation_id": str(conversation_id),
            "role": "assistant",
            "content": answer,
            "source_metadata": [source.model_dump(mode="json") for source in sources],
            "created_at": datetime.now(UTC).isoformat(),
        },
    )


@router.post("/chat", response_model=ChatResponse)
def send_chat(
    payload: ChatRequest,
    request: Request,
    principal: CurrentPrincipal,
    store: StoreDependency,
) -> ChatResponse:
    conversation: dict[str, object] | None = None
    if payload.conversation_id is not None:
        conversation = store.get_row(
            "conversations",
            {
                "id": str(payload.conversation_id),
                "user_id": str(principal.user_id),
            },
        )
        if conversation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        if payload.matter_id is not None and str(conversation.get("matter_id") or "") != str(
            payload.matter_id
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )

    matter: dict[str, object] | None = None
    if payload.matter_id is not None:
        matter = store.get_row(
            "matters",
            {"id": str(payload.matter_id), "user_id": str(principal.user_id)},
        )
        if matter is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Matter not found")
    elif conversation is not None and conversation.get("matter_id") is not None:
        matter = store.get_row(
            "matters",
            {
                "id": str(conversation["matter_id"]),
                "user_id": str(principal.user_id),
            },
        )

    conversation_id = payload.conversation_id or uuid4()
    jurisdiction = payload.jurisdiction or _matter_jurisdiction(matter)
    knowledge, provider = _service(request)
    should_save = payload.save_conversation or conversation is not None

    if is_high_risk_question(payload.question):
        safety_message = (
            _URGENT_SAFETY_NOTICE_TE if payload.language == "te" else _URGENT_SAFETY_NOTICE
        )
        result = ChatResponse(
            conversation_id=conversation_id,
            answer=safety_message,
            verification_status="needs_verification",
            sources=[],
            safety_notice=True,
        )
    elif not jurisdiction and requires_jurisdiction(payload.question):
        follow_up = (
            _JURISDICTION_QUESTION_TE if payload.language == "te" else _JURISDICTION_QUESTION
        )
        result = ChatResponse(
            conversation_id=conversation_id,
            answer=follow_up,
            verification_status="needs_verification",
            sources=[],
            needs_more_information=True,
            follow_up_question=follow_up,
        )
    else:
        as_of = payload.as_of or date.today()
        passages = knowledge.retrieve(
            payload.question,
            jurisdiction=jurisdiction,
            authority=payload.authority,
            as_of=as_of,
        )
        try:
            generated_claims = (
                provider.generate(payload.question, payload.language, passages) if passages else []
            )
        except GeminiProviderError as error:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The answer service is temporarily unavailable. Please try again.",
            ) from error
        claims = knowledge.validate_claims(generated_claims, passages)
        claim_by_chunk = {chunk_id for claim in claims for chunk_id in claim.cited_chunk_ids}
        cited_passages = [passage for passage in passages if passage.chunk_id in claim_by_chunk]
        unique_sources: dict[UUID, ChatSource] = {}
        for passage in cited_passages:
            unique_sources.setdefault(passage.source_id, _to_chat_source(passage))

        if not claims:
            result = ChatResponse(
                conversation_id=conversation_id,
                answer=_CANNOT_VERIFY,
                verification_status="needs_verification",
                sources=[],
            )
        else:
            excerpts = "\n\n".join(claim.text for claim in claims)
            answer = f"Relevant official-source text (quoted):\n\n{excerpts}"
            sources = list(unique_sources.values())
            verification_status: Literal["verified", "needs_verification"] = (
                "verified"
                if sources and all(source.freshness_status == "current" for source in sources)
                else "needs_verification"
            )
            result = ChatResponse(
                conversation_id=conversation_id,
                answer=answer,
                verification_status=verification_status,
                sources=sources,
            )

    if should_save:
        _persist_conversation(
            store,
            user_id=principal.user_id,
            conversation_id=conversation_id,
            matter_id=payload.matter_id
            or (
                UUID(str(conversation["matter_id"]))
                if conversation is not None and conversation.get("matter_id")
                else None
            ),
            language=payload.language,
            question=payload.question,
            answer=result.answer,
            sources=result.sources,
            existing=conversation,
        )
    return result

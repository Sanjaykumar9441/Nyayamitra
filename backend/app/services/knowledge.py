from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Protocol
from urllib.parse import urlparse
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from app.adapters.embeddings import (
    EmbeddingsAdapter,
    LocalHashEmbeddings,
    cosine_similarity,
)
from app.core.database import DataStore

_OFFICIAL_HOSTS = frozenset(
    {
        "indiacode.nic.in",
        "nalsa.gov.in",
        "tele-law.in",
        "cybercrime.gov.in",
        "consumerhelpline.gov.in",
        "rtionline.gov.in",
        "gov.in",
        "nic.in",
    }
)
_MAX_CHUNK_CHARACTERS = 1200
_CHUNK_OVERLAP_CHARACTERS = 160
_WHITESPACE = re.compile(r"\s+")
_WORD = re.compile(r"[^\W_]+", flags=re.UNICODE)


class SourceSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=200_000)
    page_or_section: str | None = Field(default=None, max_length=200)


class LegalSourceManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID | None = None
    title: str = Field(min_length=1, max_length=500)
    authority: str = Field(min_length=1, max_length=300)
    url: HttpUrl
    jurisdiction: str | None = Field(default=None, max_length=200)
    document_type: str | None = Field(default=None, max_length=120)
    publication_date: date | None = None
    effective_date: date | None = None
    last_verified_at: datetime | None = None
    version: str = Field(min_length=1, max_length=100)
    status: str = Field(pattern=r"^(verified|unverified)$")
    sections: list[SourceSection] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def verified_records_require_review_date(self) -> LegalSourceManifest:
        if sum(len(section.text) for section in self.sections) > 800_000:
            raise ValueError("A source manifest cannot exceed 800,000 characters")
        if self.status == "verified" and self.last_verified_at is None:
            raise ValueError("Verified sources require last_verified_at")
        if self.last_verified_at is not None and self.last_verified_at.utcoffset() is None:
            raise ValueError("last_verified_at must include a timezone")
        return self


@dataclass(frozen=True, slots=True)
class RetrievedPassage:
    chunk_id: UUID
    source_id: UUID
    text: str
    page_or_section: str | None
    score: float
    source: dict[str, object]


@dataclass(frozen=True, slots=True)
class GeneratedClaim:
    text: str
    cited_chunk_ids: tuple[UUID, ...]


class GroundedAnswerProvider(Protocol):
    def generate(
        self,
        question: str,
        language: str,
        passages: list[RetrievedPassage],
    ) -> list[GeneratedClaim]: ...


class MockGroundedAnswerProvider:
    """Returns a verbatim excerpt; it does not generate legal interpretation."""

    def generate(
        self,
        question: str,
        language: str,
        passages: list[RetrievedPassage],
    ) -> list[GeneratedClaim]:
        del question, language
        if not passages:
            return []
        passage = passages[0]
        return [GeneratedClaim(passage.text, (passage.chunk_id,))]


class KnowledgeService:
    def __init__(
        self,
        store: DataStore,
        embeddings: EmbeddingsAdapter | None = None,
        *,
        official_hosts: frozenset[str] = _OFFICIAL_HOSTS,
    ) -> None:
        self._store = store
        self._embeddings = embeddings or LocalHashEmbeddings()
        self._official_hosts = official_hosts

    def ingest(self, manifest: LegalSourceManifest) -> tuple[UUID, int]:
        source_id = manifest.id or uuid4()
        source_url = str(manifest.url)
        parsed_url = urlparse(source_url)
        host = (parsed_url.hostname or "").lower().rstrip(".")
        if (
            parsed_url.scheme != "https"
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.port not in {None, 443}
            or not self._is_official_host(host)
        ):
            raise ValueError("Legal sources must use HTTPS on an approved official domain")
        if manifest.status == "verified":
            last_verified = manifest.last_verified_at
            if last_verified is None or last_verified > datetime.now(UTC):
                raise ValueError("Verified sources require a valid past verification timestamp")

        existing = self._store.get_row("legal_sources", {"id": str(source_id)})
        if existing is not None and existing.get("version") == manifest.version:
            raise ValueError("This source version has already been ingested")

        chunks = self._make_chunks(manifest.sections)
        if existing is not None:
            self._store.update_rows(
                "legal_sources",
                {"id": str(source_id)},
                {"status": "unverified"},
            )
        else:
            self._store.insert_row(
                "legal_sources",
                self._source_values(manifest, source_id, status="unverified"),
            )

        ingested_at = datetime.now(UTC).isoformat()
        for index, (text, page_or_section) in enumerate(chunks):
            self._store.insert_row(
                "legal_chunks",
                {
                    "id": str(uuid4()),
                    "source_id": str(source_id),
                    "text": text,
                    "page_or_section": page_or_section,
                    "embedding": json.dumps(self._embeddings.embed(text)),
                    "version": manifest.version,
                    "chunk_index": index,
                    "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                },
            )

        self._store.update_rows(
            "legal_sources",
            {"id": str(source_id)},
            {
                **self._source_values(manifest, source_id, status=manifest.status),
                "ingested_at": ingested_at,
            },
        )
        return source_id, len(chunks)

    def retrieve(
        self,
        question: str,
        *,
        jurisdiction: str | None,
        as_of: date,
        authority: str | None = None,
        limit: int = 5,
    ) -> list[RetrievedPassage]:
        sources = {
            str(source["id"]): source
            for source in self._store.list_rows("legal_sources", {}, limit=1000)
            if self._source_is_eligible(
                source,
                jurisdiction=jurisdiction,
                authority=authority,
                as_of=as_of,
            )
        }
        if not sources:
            return []

        query_terms = set(self._terms(question))
        query_vector = self._embeddings.embed(question)
        scored: list[RetrievedPassage] = []
        chunks = self._store.list_rows("legal_chunks", {}, limit=1000)
        for chunk in chunks:
            source_id = str(chunk.get("source_id", ""))
            source = sources.get(source_id)
            if source is None or chunk.get("version") != source.get("version"):
                continue
            text = str(chunk.get("text", ""))
            chunk_terms = set(self._terms(text))
            keyword_score = len(query_terms & chunk_terms) / max(
                1.0,
                (len(query_terms) * len(chunk_terms)) ** 0.5,
            )
            try:
                embedding_json = json.loads(str(chunk["embedding"]))
                stored_embedding = tuple(float(value) for value in embedding_json)
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                stored_embedding = self._embeddings.embed(text)
            semantic_score = max(0.0, cosine_similarity(query_vector, stored_embedding))
            score = 0.55 * keyword_score + 0.45 * semantic_score
            if score <= 0.01:
                continue
            scored.append(
                RetrievedPassage(
                    chunk_id=UUID(str(chunk["id"])),
                    source_id=UUID(source_id),
                    text=text,
                    page_or_section=(
                        str(chunk["page_or_section"])
                        if chunk.get("page_or_section") is not None
                        else None
                    ),
                    score=score,
                    source=source,
                )
            )

        return sorted(scored, key=lambda passage: passage.score, reverse=True)[:limit]

    def is_verified_source(self, source: dict[str, object]) -> bool:
        if source.get("status") != "verified":
            return False
        parsed_url = urlparse(str(source.get("url", "")))
        host = (parsed_url.hostname or "").lower().rstrip(".")
        if (
            parsed_url.scheme != "https"
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.port not in {None, 443}
            or not self._is_official_host(host)
        ):
            return False
        verified_at = source.get("last_verified_at")
        if verified_at is None:
            return False
        try:
            verified_date = (
                verified_at.date()
                if isinstance(verified_at, datetime)
                else date.fromisoformat(str(verified_at)[:10])
            )
        except ValueError:
            return False
        return verified_date <= datetime.now(UTC).date()

    def validate_claims(
        self,
        claims: list[GeneratedClaim],
        passages: list[RetrievedPassage],
    ) -> list[GeneratedClaim]:
        retrieved = {passage.chunk_id: passage for passage in passages}
        validated: list[GeneratedClaim] = []
        for claim in claims:
            normalized_claim = self._normalize(claim.text)
            if not normalized_claim:
                continue
            for cited_id in claim.cited_chunk_ids:
                passage = retrieved.get(cited_id)
                if passage is not None and normalized_claim == self._normalize(passage.text):
                    validated.append(GeneratedClaim(claim.text.strip(), (cited_id,)))
                    break
        return validated

    def _source_is_eligible(
        self,
        source: dict[str, object],
        *,
        jurisdiction: str | None,
        authority: str | None,
        as_of: date,
    ) -> bool:
        if not self.is_verified_source(source):
            return False
        if authority and str(source.get("authority") or "").casefold() != authority.casefold():
            return False

        effective_date = source.get("effective_date")
        if effective_date is not None:
            try:
                if date.fromisoformat(str(effective_date)[:10]) > as_of:
                    return False
            except ValueError:
                return False

        source_jurisdiction = str(source.get("jurisdiction") or "").strip().casefold()
        if jurisdiction:
            requested_parts = [part.strip().casefold() for part in jurisdiction.split(",")]
            if source_jurisdiction not in {*requested_parts, jurisdiction.casefold(), "india"}:
                return False
        return True

    def _is_official_host(self, host: str) -> bool:
        return any(
            host == domain
            or host.endswith(f".{domain}")
            or (domain in {"gov.in", "nic.in"} and host.endswith(f".{domain}"))
            for domain in self._official_hosts
        )

    @staticmethod
    def _source_values(
        manifest: LegalSourceManifest,
        source_id: UUID,
        *,
        status: str,
    ) -> dict[str, object]:
        return {
            "id": str(source_id),
            "title": manifest.title,
            "authority": manifest.authority,
            "url": str(manifest.url),
            "jurisdiction": manifest.jurisdiction,
            "document_type": manifest.document_type,
            "publication_date": (
                manifest.publication_date.isoformat() if manifest.publication_date else None
            ),
            "effective_date": (
                manifest.effective_date.isoformat() if manifest.effective_date else None
            ),
            "last_verified_at": (
                manifest.last_verified_at.isoformat() if manifest.last_verified_at else None
            ),
            "version": manifest.version,
            "status": status,
        }

    @staticmethod
    def _make_chunks(sections: list[SourceSection]) -> list[tuple[str, str | None]]:
        chunks: list[tuple[str, str | None]] = []
        for section in sections:
            text = _WHITESPACE.sub(" ", section.text).strip()
            while text:
                if len(text) <= _MAX_CHUNK_CHARACTERS:
                    chunks.append((text, section.page_or_section))
                    break
                split_at = text.rfind(" ", 0, _MAX_CHUNK_CHARACTERS + 1)
                if split_at < _MAX_CHUNK_CHARACTERS // 2:
                    split_at = _MAX_CHUNK_CHARACTERS
                chunks.append((text[:split_at].strip(), section.page_or_section))
                next_start = max(1, split_at - _CHUNK_OVERLAP_CHARACTERS)
                text = text[next_start:].strip()
        return chunks

    @staticmethod
    def _terms(text: str) -> list[str]:
        return [term.casefold() for term in _WORD.findall(text) if len(term) > 1]

    @staticmethod
    def _normalize(text: str) -> str:
        return _WHITESPACE.sub(" ", text).strip().casefold()


def requires_jurisdiction(question: str) -> bool:
    jurisdiction_sensitive_terms = (
        "consumer complaint",
        "consumer grievance",
        "rti",
        "right to information",
        "tenancy",
        "tenant",
        "landlord",
        "rental",
        "employment",
        "wages",
        "property",
        "land dispute",
        "family law",
        "divorce",
        "district legal services",
        "state law",
        "government grievance",
    )
    normalized = question.casefold()
    return any(term in normalized for term in jurisdiction_sensitive_terms)


def is_high_risk_question(question: str) -> bool:
    urgent_terms = (
        "immediate danger",
        "in danger right now",
        "someone is hurting me",
        "domestic violence",
        "child abuse",
        "arrested",
        "detained",
        "suicide",
        "self harm",
        "threatened to kill",
        "urgent deadline today",
        "deadline is today",
        "ప్రాణహాని",
        "గృహహింస",
        "అరెస్టు",
        "ఆత్మహత్య",
    )
    normalized = question.casefold()
    return any(term in normalized for term in urgent_terms)

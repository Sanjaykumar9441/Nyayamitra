from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from app.adapters.llm import GeminiExtractiveAnswerProvider, GeminiProviderError
from app.services.knowledge import GeneratedClaim, RetrievedPassage


class FakeModels:
    def __init__(self, response_text: str | None = None, error: Exception | None = None) -> None:
        self.response_text = response_text
        self.error = error
        self.calls = 0

    def generate_content(self, **_: object) -> SimpleNamespace:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return SimpleNamespace(text=self.response_text)


def make_passage() -> RetrievedPassage:
    return RetrievedPassage(
        chunk_id=uuid4(),
        source_id=uuid4(),
        text="Exact reviewed source passage.",
        page_or_section="Section 1",
        score=1.0,
        source={"title": "Reviewed source"},
    )


def test_gemini_selects_only_source_ids_and_leaves_exact_text_validation_downstream() -> None:
    passage = make_passage()
    models = FakeModels(
        '{"claims":['
        f'{{"text":"{passage.text}","cited_chunk_ids":["{passage.chunk_id}"]}},'
        '{"text":"unsupported","cited_chunk_ids":["not-a-source-id"]},'
        '{"text":"uncited","cited_chunk_ids":[]}]}'
    )
    provider = GeminiExtractiveAnswerProvider(
        "test-key",
        client=SimpleNamespace(models=models),  # type: ignore[arg-type]
    )

    claims = provider.generate("Question", "en", [passage])

    assert claims == [GeneratedClaim(passage.text, (passage.chunk_id,))]
    assert models.calls == 1


def test_gemini_does_not_call_provider_without_retrieved_passages() -> None:
    models = FakeModels('{"claims":[]}')
    provider = GeminiExtractiveAnswerProvider(
        "test-key",
        client=SimpleNamespace(models=models),  # type: ignore[arg-type]
    )

    assert provider.generate("Question", "en", []) == []
    assert models.calls == 0


@pytest.mark.parametrize(
    "response_text",
    [None, "not json", '{"not_claims":[]}'],
)
def test_gemini_rejects_empty_malformed_or_wrong_shape_responses(
    response_text: str | None,
) -> None:
    provider = GeminiExtractiveAnswerProvider(
        "test-key",
        client=SimpleNamespace(models=FakeModels(response_text)),  # type: ignore[arg-type]
    )

    with pytest.raises(GeminiProviderError):
        provider.generate("Question", "en", [make_passage()])


def test_gemini_wraps_transport_errors_without_silently_falling_back() -> None:
    provider = GeminiExtractiveAnswerProvider(
        "test-key",
        client=SimpleNamespace(models=FakeModels(error=httpx.ConnectError("unavailable"))),  # type: ignore[arg-type]
    )

    with pytest.raises(GeminiProviderError, match="provider is unavailable"):
        provider.generate("Question", "en", [make_passage()])

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from typing import Protocol


class EmbeddingsAdapter(Protocol):
    def embed(self, text: str) -> tuple[float, ...]: ...


class LocalHashEmbeddings:
    """Deterministic, dependency-free embeddings for demo retrieval."""

    def __init__(self, dimensions: int = 256) -> None:
        self._dimensions = dimensions

    def embed(self, text: str) -> tuple[float, ...]:
        terms = re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)
        features = Counter(terms)
        for term in terms:
            if len(term) >= 3:
                features.update(f"{term[index : index + 3]}" for index in range(len(term) - 2))

        vector = [0.0] * self._dimensions
        for feature, frequency in features.items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            index = value % self._dimensions
            sign = 1.0 if value & (1 << 63) else -1.0
            vector[index] += sign * (1.0 + math.log(frequency))

        magnitude = math.sqrt(sum(component * component for component in vector))
        if magnitude == 0:
            return tuple(vector)
        return tuple(component / magnitude for component in vector)


def cosine_similarity(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    return sum(a * b for a, b in zip(left, right, strict=True))

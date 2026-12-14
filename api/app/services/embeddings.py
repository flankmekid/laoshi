"""Text embeddings for long-term memory.

`local` runs a small multilingual sentence-transformers model on CPU. If it cannot
be imported or loaded, the API keeps working with a deterministic hashed embedding
and reports the fallback in /api/health. Both produce vector(384).
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
from typing import Protocol

import anyio

from app.config import Settings

log = logging.getLogger("laoshi.embeddings")


class Embedder(Protocol):
    name: str

    async def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]: ...


class HashEmbedder:
    """Cheap offline fallback: hashed character bigrams/trigrams, L2 normalized."""

    name = "hash-fallback"

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def _one(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        normalized = re.sub(r"\s+", " ", (text or "").lower())
        pieces: list[str] = []
        if any("\u4e00" <= ch <= "\u9fff" for ch in normalized):
            pieces.extend(list(normalized))
            pieces.extend(normalized[i : i + 2] for i in range(len(normalized) - 1))
        parts = normalized.split()
        pieces.extend(parts)
        pieces.extend(parts[i] + " " + parts[i + 1] for i in range(len(parts) - 1))
        for piece in pieces:
            if not piece.strip():
                continue
            digest = hashlib.blake2b(piece.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(v * v for v in vector))
        if norm:
            vector = [v / norm for v in vector]
        return vector

    async def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        return [self._one(t) for t in texts]


class LocalEmbedder:
    def __init__(self, model_name: str, dim: int) -> None:
        self.model_name = model_name
        self.dim = dim
        self.name = f"sentence-transformers:{model_name}"
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            log.info("loading embedding model %s", self.model_name)
            self._model = SentenceTransformer(self.model_name, device="cpu")
            model_dim = self._model.get_sentence_embedding_dimension()
            if model_dim != self.dim:
                raise RuntimeError(
                    f"embedding model {self.model_name} has dimension {model_dim}, "
                    f"migration expects {self.dim}"
                )
        return self._model

    def _encode(self, texts: list[str]) -> list[list[float]]:
        model = self._load()
        vectors = model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
        )
        return [[float(x) for x in row] for row in vectors]

    async def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        if not texts:
            return []
        prefix = ""
        if "e5" in self.model_name.lower():
            prefix = "query: " if query else "passage: "
        prepared = [prefix + t for t in texts]
        return await anyio.to_thread.run_sync(self._encode, prepared)


def build_embedder(settings: Settings) -> Embedder:
    if settings.embeddings_provider.lower() == "hash":
        return HashEmbedder(settings.embedding_dim)
    try:
        embedder = LocalEmbedder(settings.embedding_model, settings.embedding_dim)
        # Load lazily, but surface a missing dependency at startup rather than at first memory.
        import sentence_transformers  # noqa: F401

        return embedder
    except Exception as e:  # noqa: BLE001
        log.error(
            "local embeddings unavailable (%s); using %s. Install the `embeddings` extra.",
            e,
            HashEmbedder.name,
        )
        fallback = HashEmbedder(settings.embedding_dim)
        fallback.name = "hash-fallback"
        fallback._fallback_reason = str(e)  # type: ignore[attr-defined]
        return fallback


async def embedder_health(embedder: Embedder) -> dict:
    return {"provider": embedder.name, "dim": getattr(embedder, "dim", None)}

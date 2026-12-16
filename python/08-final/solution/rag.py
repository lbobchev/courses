"""RAG Core — complete solution."""

import asyncio
import math
from collections.abc import AsyncGenerator, Iterator
from dataclasses import dataclass, field
from typing import Protocol


def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> Iterator[str]:
    """Split text into overlapping chunks."""
    step = chunk_size - overlap
    for i in range(0, max(len(text), 1), step):
        yield text[i : i + chunk_size]


class EmbeddingProvider(Protocol):
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


@dataclass
class MockEmbeddingProvider:
    dimension: int = 128

    async def embed(self, texts: list[str]) -> list[list[float]]:
        await asyncio.sleep(0.01)  # simulate API latency
        return [
            [hash(t) % 1000 / 1000.0 for _ in range(self.dimension)]
            for t in texts
        ]


@dataclass
class Chunk:
    id: int
    text: str
    embedding: list[float] = field(repr=False)
    document: str = ""


class VectorStore:
    """In-memory vector store with cosine similarity search."""

    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._next_id: int = 0

    def add_chunk(self, chunk: Chunk) -> None:
        self._chunks.append(chunk)

    def add_chunks(self, chunks: list[Chunk]) -> None:
        self._chunks.extend(chunks)

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[tuple[Chunk, float]]:
        scored = [
            (chunk, self._cosine_similarity(query_embedding, chunk.embedding))
            for chunk in self._chunks
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def __len__(self) -> int:
        return len(self._chunks)


def build_prompt(context: str, query: str) -> str:
    return (
        f"You are a helpful assistant. Answer the question based on the provided context.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {query}\n\n"
        f"Answer:"
    )


async def mock_llm_stream(prompt: str) -> AsyncGenerator[str]:
    """Mock LLM that streams a response word by word."""
    response = (
        f"Based on the provided context, the answer relates to the documents uploaded. "
        f"The key information found indicates that this is a RAG system demonstration."
    )
    for word in response.split():
        await asyncio.sleep(0.05)
        yield word + " "

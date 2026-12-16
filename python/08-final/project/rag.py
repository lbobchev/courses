"""RAG Core — TODO: implement all sections.

Text chunking, embeddings, vector search for RAG pipeline.
"""

import math
from collections.abc import AsyncGenerator, Iterator
from dataclasses import dataclass, field
from typing import Any, Protocol


# === Text Chunking ===

# TODO: Implement a generator that yields text chunks
# with configurable chunk_size and overlap
def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> Iterator[str]:
    """Split text into overlapping chunks.

    yield text[i : i + chunk_size] for i in range(0, len(text), chunk_size - overlap)
    """
    ...


# === Embedding ===

# TODO: Define an EmbeddingProtocol with a method embed(texts: list[str]) -> list[list[float]]
class EmbeddingProvider(Protocol):
    ...


# TODO: Implement a MockEmbeddingProvider that returns deterministic vectors
@dataclass
class MockEmbeddingProvider:
    dimension: int = 128

    async def embed(self, texts: list[str]) -> list[list[float]]:
        ...


# === Vector Store ===

@dataclass
class Chunk:
    """A single document chunk with its embedding."""
    id: int
    text: str
    embedding: list[float] = field(repr=False)
    document: str = ""


# TODO: Implement a VectorStore class
# - add_chunk(chunk) / add_chunks(chunks)
# - search(query_embedding, top_k) -> list[tuple[Chunk, float]]
# - Use cosine similarity for scoring
class VectorStore:
    ...


# === RAG Pipeline ===

# TODO: Implement build_prompt(context: str, query: str) -> str
# Combines retrieved context with the user's question into a prompt
def build_prompt(context: str, query: str) -> str:
    ...


# TODO: Implement a mock LLM stream
# async def mock_llm_stream(prompt: str) -> AsyncGenerator[str]:
# Yield tokens word by word with a small async delay

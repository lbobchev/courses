# Module 08: Final Project — RAG Document Q&A

## Overview
Build a Retrieval-Augmented Generation (RAG) system: upload PDFs, chunk them, generate embeddings, and answer questions about the documents via an LLM. This combines the skills of the 7 earlier modules: types, dataclasses, generators, async code, and FastAPI. It targets Python 3.15 and runs on Python 3.13 or later.

## Skills Applied

| Module | Concept | Usage in this project |
|---|---|---|
| 01 | Migration basics | File I/O, `if __name__ == "__main__":` |
| 02 | Type hints + testing | `mypy --strict`, `pytest` parametrized tests, `AsyncGenerator[str]` |
| 03 | Dataclasses, Protocols | Document chunks, embedding models |
| 04 | Generators, decorators | Streaming text chunks, `@timer` |
| 05 | Dunder methods + pattern matching | Document chunk `__repr__`, `match` on query type |
| 06 | Async + FastAPI | Upload endpoint, streaming Q&A endpoint |
| 07 | Descriptors + metaclasses | (Optional) ORM for storing chunks |

## Architecture

```
Client → POST /upload (PDF) → chunk generator → embedding → vector store
Client → POST /query (text) → embed query → vector search → context → LLM → stream response
```

### Key Components

1. **Text chunking** (generators from Module 04) — yield overlapping chunks
2. **Embedding** (async HTTP client from Module 06) — call an embedding API
3. **Vector search** — simple cosine similarity over in-memory store
4. **RAG prompt** — combine user query + retrieved context
5. **Streaming response** — FastAPI `StreamingResponse` with `async gen`
6. **Type hints** everywhere (Module 02)
7. **Pydantic models** for request/response (Module 03)
8. **pytest integration tests** — upload a document, query it, verify answer

### Set up and run

The `pyproject.toml` file in this folder lists `fastapi[standard]`, `pydantic`, `uvicorn`, and `httpx`. The `dev` group has `pytest`, `mypy`, and `ruff`. `fastapi[standard]` also installs `python-multipart`, which `UploadFile` needs for file uploads.

```bash
uv sync
uv run fastapi dev solution/main.py
uv run mypy --strict solution
```

The second way: `python -m venv .venv`, activate it, `pip install "fastapi[standard]" pytest mypy`, then `fastapi dev solution/main.py`.

Test the app with `fastapi.testclient.TestClient`. It needs `httpx` and does not open a network port.

### Data Flow

```python
@app.post("/upload")
async def upload_document(file: UploadFile) -> dict[str, int]:
    text = await file.read()
    chunks = chunk_text(text.decode())           # generator
    embeddings = await embed_chunks(chunks)       # async gather
    store_vectors(embeddings)                     # in-memory
    return {"chunks": len(chunks)}

@app.post("/query")
async def query_document(query: str) -> StreamingResponse:
    q_emb = await embed_text(query)
    results = search_vectors(q_emb, top_k=5)      # cosine similarity
    context = "\n".join(r.text for r in results)
    prompt = f"Context: {context}\n\nQuestion: {query}"
    return StreamingResponse(
        llm_stream(prompt),
        media_type="text/event-stream",
    )
```

## Project Requirements

1. FastAPI app with `POST /upload` and `POST /query`
2. Text chunking with configurable chunk size / overlap
3. In-memory vector storage with cosine similarity
4. LLM client that streams responses (mock or real)
5. Type hints throughout (pass `mypy --strict`)
6. pytest integration tests

### Exercises
1. Add persistent vector storage (SQLite + JSON). Do not use `pickle` for data that a user can change: the `pickle` documentation says to never unpickle data from an untrusted source
2. Support multiple document formats (PDF, DOCX, TXT)
3. Add a `@retry` decorator for embedding API calls
4. Implement a relevance score filter
5. Add a `/documents` endpoint listing all indexed files
6. Benchmark chunking strategies (size, overlap)

## Sources

- https://fastapi.tiangolo.com/fastapi-cli/ — `fastapi dev` and `fastapi run`; the `fastapi[standard]` install (checked 2026-12-16)
- https://fastapi.tiangolo.com/tutorial/testing/ — `TestClient` needs `httpx` (checked 2026-12-16)
- https://docs.python.org/3/library/pickle.html — Never unpickle data that could come from an untrusted source (checked 2026-12-16)
- https://docs.python.org/3/library/collections.abc.html — `AsyncGenerator[str]` with one argument: not confirmed on this page; it is accepted by mypy 2.5.0 and by Python 3.15.3 in the checks of this course (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.14.html — Deferred evaluation of annotations. The `solution/` files of this module have no forward references, so they do not need `from __future__ import annotations` on Python 3.13 or on 3.15 (checked 2026-12-16)

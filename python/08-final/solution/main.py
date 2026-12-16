"""RAG Q&A API — complete solution."""

from collections.abc import AsyncGenerator

from fastapi import FastAPI, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from rag import (
    Chunk,
    MockEmbeddingProvider,
    VectorStore,
    build_prompt,
    chunk_text,
    mock_llm_stream,
)


class UploadResponse(BaseModel):
    filename: str
    chunk_count: int


class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    answer: str


app = FastAPI(title="RAG Document Q&A")

embedding_provider = MockEmbeddingProvider()
vector_store = VectorStore()
document_store: dict[str, str] = {}


@app.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile) -> UploadResponse:
    content = await file.read()
    text = content.decode("utf-8")
    filename = file.filename or "unknown"
    document_store[filename] = text

    chunks_text = list(chunk_text(text))
    embeddings = await embedding_provider.embed(chunks_text)

    start_id = len(vector_store)
    chunks = [
        Chunk(id=start_id + i, text=t, embedding=embeddings[i], document=filename)
        for i, t in enumerate(chunks_text)
    ]
    vector_store.add_chunks(chunks)

    return UploadResponse(filename=filename, chunk_count=len(chunks))


@app.post("/query")
async def query_document(req: QueryRequest) -> StreamingResponse:
    q_emb = (await embedding_provider.embed([req.query]))[0]
    results = vector_store.search(q_emb, top_k=5)

    if not results:
        return StreamingResponse(
            iter(["No relevant documents found."]),
            media_type="text/plain",
        )

    context = "\n\n".join(chunk.text for chunk, _score in results)
    prompt = build_prompt(context, req.query)

    async def stream() -> AsyncGenerator[str]:
        async for token in mock_llm_stream(prompt):
            yield token

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/documents")
async def list_documents() -> dict[str, list[str]]:
    return {"documents": list(document_store.keys())}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}

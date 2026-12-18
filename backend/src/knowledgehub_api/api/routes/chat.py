from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from knowledgehub_api.logging_setup import get_logger
from knowledgehub_api.rag.chain import answer_question
from knowledgehub_api.rag.retriever import retrieve


log = get_logger("api.chat")


router = APIRouter(prefix="/chat", tags=["chat"])


Role = Literal["system", "user", "assistant"]


class ChatMessage(BaseModel):
    role: Role
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)
    k: int = 4
    mode: Literal["vector", "bm25", "hybrid"] | None = None  # None → settings default


class CitationOut(BaseModel):
    source: str
    page: int | None
    chunk_index: int | None
    score: float


class ChatResponse(BaseModel):
    content: str
    model: str
    citations: list[CitationOut]


@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    """
    Grounded chat: embeds the latest user message, retrieves top-k chunks
    from Chroma, and asks the LLM to answer using only those chunks.
    """
    user_turns = [m for m in req.messages if m.role == "user"]
    if not user_turns:
        raise HTTPException(status_code=400, detail="No user message")

    question = user_turns[-1].content
    history = [
        (m.role, m.content) for m in req.messages[:-1] if m.role in ("user", "assistant")
    ]

    log.info(
        f"[API] POST /api/chat question='{question[:80]}' "
        f"history_turns={len(history)} k={req.k}"
    )

    try:
        ans = await answer_question(question, history=history, k=req.k, mode=req.mode)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    return ChatResponse(
        content=ans.content,
        model=ans.model,
        citations=[CitationOut(**c.__dict__) for c in ans.citations],
    )


# ---- Debug endpoint: see retrieval alone, no LLM involved ----


class RetrievedOut(BaseModel):
    text: str
    source: str
    page: int | None
    chunk_index: int | None
    document_id: str | None
    score: float


class RetrieveResponse(BaseModel):
    query: str
    k: int
    hits: list[RetrievedOut]


@router.get("/retrieve", response_model=RetrieveResponse)
def debug_retrieve(
    q: str,
    k: int = 4,
    mode: Literal["vector", "bm25", "hybrid"] | None = None,
) -> RetrieveResponse:
    chunks = retrieve(q, k=k, mode=mode)
    return RetrieveResponse(
        query=q,
        k=k,
        hits=[
            RetrievedOut(
                text=c.text,
                source=c.metadata.get("source", "unknown"),
                page=c.metadata.get("page"),
                chunk_index=c.metadata.get("chunk_index"),
                document_id=c.metadata.get("document_id"),
                score=c.score,
            )
            for c in chunks
        ],
    )

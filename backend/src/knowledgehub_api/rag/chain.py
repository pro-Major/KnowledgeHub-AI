"""
RAG Step 5 — Grounded chat.

Given (chat history, latest question):
  1. retrieve top-k chunks for the question
  2. format them as context with [source:page] tags
  3. prepend a grounding system prompt and send to the LLM
  4. return answer + the citations used
"""

from dataclasses import dataclass

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from knowledgehub_api.llm import get_chat_model
from knowledgehub_api.logging_setup import get_logger, timed
from knowledgehub_api.rag.retriever import RetrievedChunk, retrieve


log = get_logger("rag.chain")


SYSTEM_PROMPT = """You are a helpful assistant that answers questions using the \
provided context from the user's documents.

Rules:
- Use ONLY the information in the context. Do not rely on outside knowledge.
- If the context does not contain the answer, say "I don't know based on the provided documents."
- When you use a fact from the context, cite it inline as [source:page].
- Keep answers concise and specific.

Context:
{context}
"""


@dataclass
class Citation:
    source: str
    page: int | None
    chunk_index: int | None
    score: float


@dataclass
class RagAnswer:
    content: str
    citations: list[Citation]
    model: str


def _extract_text(content) -> str:
    """
    LangChain chat models can return either a plain string or a list of
    content parts like [{'type': 'text', 'text': '...'}, ...] (Gemini does this).
    Normalize both to a single string.
    """
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for p in content:
            if isinstance(p, str):
                parts.append(p)
            elif isinstance(p, dict) and p.get("type") == "text":
                parts.append(p.get("text", ""))
        return "".join(parts)
    return str(content)


def _format_context(chunks: list[RetrievedChunk]) -> str:
    """Render retrieved chunks as a labeled block the LLM can cite."""
    if not chunks:
        return "(no relevant context found)"
    parts = []
    for c in chunks:
        src = c.metadata.get("source", "unknown")
        page = c.metadata.get("page_label") or c.metadata.get("page")
        header = f"[source: {src} page: {page}]"
        parts.append(f"{header}\n{c.text}")
    return "\n\n".join(parts)


def _to_citations(chunks: list[RetrievedChunk]) -> list[Citation]:
    return [
        Citation(
            source=c.metadata.get("source", "unknown"),
            page=c.metadata.get("page"),
            chunk_index=c.metadata.get("chunk_index"),
            score=c.score,
        )
        for c in chunks
    ]


async def answer_question(
    question: str,
    history: list[tuple[str, str]] | None = None,
    k: int = 4,
    mode: str | None = None,
) -> RagAnswer:
    """
    history is a list of (role, content) pairs from earlier in the conversation,
    where role is 'user' or 'assistant'. The current question is NOT in history.
    mode: 'vector' | 'bm25' | 'hybrid' | None (defaults to settings.retrieval_mode).
    """
    log.info(f"[RAG:CHAIN] start question='{question[:80]}' k={k} mode={mode or 'default'}")
    chunks = retrieve(question, k=k, mode=mode)
    context = _format_context(chunks)

    log.info(
        f"[RAG:PROMPT] built grounding prompt with {len(chunks)} chunk(s), "
        f"context_chars={len(context)}"
    )

    messages = [SystemMessage(content=SYSTEM_PROMPT.format(context=context))]
    for role, content in history or []:
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    messages.append(HumanMessage(content=question))

    model = get_chat_model()
    log.info(f"[RAG:LLM] calling model='{getattr(model, 'model', 'unknown')}' "
             f"messages={len(messages)}")
    with timed(log, "[RAG:LLM]", "awaiting model response"):
        result = await model.ainvoke(messages)
    content = _extract_text(result.content)
    log.info(f"[RAG:LLM] answer_chars={len(content)} citations={len(chunks)}")

    return RagAnswer(
        content=content,
        citations=_to_citations(chunks),
        model=getattr(model, "model", "unknown"),
    )

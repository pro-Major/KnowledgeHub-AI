from typing import Literal

from fastapi import APIRouter, HTTPException
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from knowledgehub_api.llm import get_chat_model


router = APIRouter(prefix="/chat", tags=["chat"])


Role = Literal["system", "user", "assistant"]


class ChatMessage(BaseModel):
    role: Role
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)


class ChatResponse(BaseModel):
    content: str
    model: str


def _to_lc(messages: list[ChatMessage]):
    mapping = {
        "system": SystemMessage,
        "user": HumanMessage,
        "assistant": AIMessage,
    }
    return [mapping[m.role](content=m.content) for m in messages]


@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    try:
        model = get_chat_model()
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    result = await model.ainvoke(_to_lc(req.messages))
    content = result.content if isinstance(result.content, str) else str(result.content)
    return ChatResponse(content=content, model=getattr(model, "model", "unknown"))

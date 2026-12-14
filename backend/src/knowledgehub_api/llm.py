"""
Chat LLM factory. Swappable behind the LangChain BaseChatModel interface.
Current provider: Google Gemini.
"""

from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

from knowledgehub_api.config import settings
from knowledgehub_api.logging_setup import get_logger


log = get_logger("llm")


@lru_cache(maxsize=1)
def get_chat_model() -> BaseChatModel:
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add it to backend/.env to enable chat."
        )
    log.info(f"[LLM] init provider=google model='{settings.chat_model}'")
    return ChatGoogleGenerativeAI(
        model=settings.chat_model,
        temperature=settings.chat_temperature,
        google_api_key=settings.gemini_api_key,
    )

from functools import lru_cache

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel

from knowledgehub_api.config import settings


@lru_cache(maxsize=1)
def get_chat_model() -> BaseChatModel:
    if not settings.anthropic_api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Add it to backend/.env to enable chat."
        )
    return ChatAnthropic(
        model_name=settings.chat_model,
        temperature=settings.chat_temperature,
        api_key=settings.anthropic_api_key,
        timeout=60,
        stop=None,
    )

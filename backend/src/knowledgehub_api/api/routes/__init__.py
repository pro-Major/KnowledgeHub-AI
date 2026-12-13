from fastapi import APIRouter

from knowledgehub_api.api.routes import chat, documents, health


api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(chat.router)
api_router.include_router(documents.router)

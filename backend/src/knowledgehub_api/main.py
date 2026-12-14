import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from knowledgehub_api.api.routes import api_router
from knowledgehub_api.config import settings
from knowledgehub_api.logging_setup import configure_logging


configure_logging()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    return {"service": settings.app_name, "docs": "/docs"}


def run() -> None:
    uvicorn.run(
        "knowledgehub_api.main:app",
        host="127.0.0.1",
        port=8000,
        reload=settings.environment == "development",
    )

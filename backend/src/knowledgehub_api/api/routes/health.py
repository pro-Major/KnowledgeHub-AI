from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from knowledgehub_api.db import get_session


router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    service: str


class DbHealthResponse(BaseModel):
    status: str
    database: str


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="knowledgehub-api")


@router.get("/health/db", response_model=DbHealthResponse)
async def health_db(session: AsyncSession = Depends(get_session)) -> DbHealthResponse:
    result = await session.execute(text("SELECT 1"))
    ok = result.scalar_one() == 1
    return DbHealthResponse(
        status="ok" if ok else "error",
        database="reachable" if ok else "unreachable",
    )

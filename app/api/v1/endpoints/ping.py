import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.db import get_session

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/ping")
async def ping(session: Annotated[AsyncSession, Depends(get_session)]) -> dict:
    """Check service and DB availability."""

    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        logger.exception("DB health check failed")
        return {"status": "degraded", "db_connection": False}

    return {"status": "ok", "db_connection": True}

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.db import get_session
from app.crud.manager import CRUDManager


async def get_crud_manager(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AsyncIterator[CRUDManager]:
    """Provide CRUDManager with transaction management for the request."""

    async with CRUDManager(session) as manager:
        yield manager

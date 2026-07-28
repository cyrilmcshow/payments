from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_maker


async def get_session() -> AsyncIterator[AsyncSession]:
    """Create and yield a DB session for the request."""

    async with async_session_maker() as session:
        yield session

from __future__ import annotations

from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.outbox import OutboxCRUD
from app.crud.payment import PaymentCRUD


class CRUDManager:
    """CRUD facade with transaction management."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.payments = PaymentCRUD(session)
        self.outbox = OutboxCRUD(session)

    @property
    def session(self) -> AsyncSession:
        """Return the current session for operations not covered by CRUD helpers."""

        return self._session

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self._session.rollback()
        else:
            await self._session.commit()

    async def flush(self) -> None:
        """Flush changes without committing, usually to obtain primary keys."""

        await self._session.flush()

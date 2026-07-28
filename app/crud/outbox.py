from __future__ import annotations

from datetime import datetime

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.base import CRUDBase
from app.enums import OutboxStatus
from app.models.outbox import Outbox


class OutboxCRUD(CRUDBase[Outbox]):
    """CRUD operations for outbox records."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Outbox)

    def _build_due_stmt(
        self,
        *,
        now: datetime,
        limit: int,
        routing_key: str | None = None,
        for_update: bool = False,
    ) -> Select[tuple[Outbox]]:
        stmt = (
            select(Outbox)
            .where(Outbox.status == OutboxStatus.pending)
            .where(Outbox.next_attempt_at <= now)
            .order_by(Outbox.created_at.asc())
            .limit(limit)
        )
        if routing_key is not None:
            stmt = stmt.where(Outbox.routing_key == routing_key)
        if for_update:
            stmt = stmt.with_for_update(skip_locked=True)
        return stmt

    async def claim_due_for_routing_key(
        self, *, routing_key: str, now: datetime, limit: int = 100
    ) -> list[Outbox]:
        """Select and lock outbox events for a routing key."""

        stmt = self._build_due_stmt(
            routing_key=routing_key, now=now, limit=limit, for_update=True
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

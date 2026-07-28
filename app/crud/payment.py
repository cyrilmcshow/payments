from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.base import CRUDBase
from app.models.payment import Payment
from app.schemas.db import PaymentCreateDB


class PaymentCRUD(CRUDBase[Payment]):
    """CRUD operations for payments."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Payment)

    async def get_by_idempotency_key(self, key: str) -> Payment | None:
        """Find a payment by idempotency key."""

        result = await self.session.execute(
            select(Payment).where(Payment.idempotency_key == key)
        )
        return result.scalar_one_or_none()

    async def create_if_idempotency_key_absent(
        self, payment_in: PaymentCreateDB
    ) -> tuple[Payment, bool]:
        """Atomically create a payment or return an existing one.

        Returns `(payment, created)`.
        """

        values = payment_in.model_dump(mode="json")
        values["metadata_"] = values.pop("metadata")

        stmt = (
            insert(Payment)
            .values(values)
            .on_conflict_do_nothing(index_elements=[Payment.idempotency_key])
            .returning(Payment.id)
        )
        result = await self.session.execute(stmt)
        payment_id = result.scalar_one_or_none()

        if payment_id is None:
            existing = await self.get_by_idempotency_key(payment_in.idempotency_key)
            if existing is None:
                raise RuntimeError("Payment insert conflict was not readable")
            return existing, False

        payment = await self.get(payment_id)
        if payment is None:
            raise RuntimeError("Inserted payment was not readable")
        return payment, True

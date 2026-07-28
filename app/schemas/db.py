from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import AnyHttpUrl, BaseModel, Field, field_validator

from app.enums import Currency, OutboxStatus, PaymentStatus

AMOUNT_QUANT = Decimal("0.01")


class PaymentCreateDB(BaseModel):
    amount: Decimal = Field(..., gt=Decimal(0), max_digits=18, decimal_places=2)
    currency: Currency
    description: str = Field(default="", max_length=255)
    metadata: dict[str, Any] | None = None
    status: PaymentStatus = PaymentStatus.pending
    idempotency_key: str
    idempotency_request_hash: str = Field(..., min_length=64, max_length=64)
    webhook_url: AnyHttpUrl

    @field_validator("amount")
    @classmethod
    def normalize_amount(cls, value: Decimal) -> Decimal:
        return value.quantize(AMOUNT_QUANT)


class OutboxCreateDB(BaseModel):
    routing_key: str
    event_type: str
    payload: dict[str, Any]
    status: OutboxStatus = OutboxStatus.pending

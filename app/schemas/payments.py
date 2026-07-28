from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import AnyHttpUrl, BaseModel, Field, field_validator

from app.enums import Currency, PaymentStatus

AMOUNT_QUANT = Decimal("0.01")


class PaymentCreateRequest(BaseModel):
    amount: Decimal = Field(..., gt=Decimal(0), max_digits=18, decimal_places=2)
    currency: Currency
    description: str = Field(default="", max_length=255)
    metadata: dict[str, Any] | None = None
    webhook_url: AnyHttpUrl

    @field_validator("amount")
    @classmethod
    def normalize_amount(cls, value: Decimal) -> Decimal:
        return value.quantize(AMOUNT_QUANT)


class PaymentAcceptedResponse(BaseModel):
    payment_id: uuid.UUID
    status: PaymentStatus
    created_at: datetime


class PaymentDetailResponse(BaseModel):
    payment_id: uuid.UUID
    amount: Decimal
    currency: Currency
    description: str
    metadata: dict[str, Any] | None
    status: PaymentStatus
    idempotency_key: str
    webhook_url: str
    created_at: datetime
    processed_at: datetime | None

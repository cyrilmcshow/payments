from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, status

from app.api.deps.crud import get_crud_manager
from app.crud.manager import CRUDManager
from app.enums import Currency, PaymentStatus
from app.exceptions.http import Http400Exception
from app.schemas import ErrorModel
from app.schemas.payments import (
    PaymentAcceptedResponse,
    PaymentCreateRequest,
    PaymentDetailResponse,
)
from app.services.payments import PaymentsService

router = APIRouter()
logger = logging.getLogger(__name__)
MAX_IDEMPOTENCY_KEY_LENGTH = 128


def get_idempotency_key(
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> str:
    """Return a normalized Idempotency-Key header value."""

    normalized_idempotency_key = idempotency_key.strip()
    if normalized_idempotency_key == "":
        logger.debug("Idempotency-Key is missing")
        raise Http400Exception(
            message="Idempotency-Key header is required", payload=None
        )

    if len(normalized_idempotency_key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        logger.debug("Idempotency-Key is too long")
        raise Http400Exception(
            message=(
                f"Idempotency-Key must be at most {MAX_IDEMPOTENCY_KEY_LENGTH} "
                "characters"
            ),
            payload=None,
        )

    return normalized_idempotency_key


@router.post(
    "",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=PaymentAcceptedResponse,
    responses={
        400: {
            "model": ErrorModel,
            "description": "Invalid Idempotency-Key value.",
        },
        401: {"model": ErrorModel, "description": "X-API-Key validation failed."},
        422: {"model": ErrorModel, "description": "Request validation failed."},
        500: {"model": ErrorModel, "description": "Internal service error."},
    },
)
async def create_payment(
    payment_in: PaymentCreateRequest,
    crud: Annotated[CRUDManager, Depends(get_crud_manager)],
    idempotency_key: Annotated[str, Depends(get_idempotency_key)],
) -> PaymentAcceptedResponse:
    """Create a payment and enqueue it for asynchronous processing."""

    logger.debug(
        "POST /payments",
        extra={
            "idempotency_key": idempotency_key,
            "amount": str(payment_in.amount),
            "currency": payment_in.currency.value,
        },
    )

    payment = await PaymentsService.create_payment(
        crud=crud, idempotency_key=idempotency_key, payment_in=payment_in
    )

    logger.info(
        "Payment accepted",
        extra={
            "payment_id": str(payment.id),
            "status": payment.status,
            "idempotency_key": idempotency_key,
        },
    )

    return PaymentAcceptedResponse(
        payment_id=payment.id,
        status=PaymentStatus(payment.status),
        created_at=payment.created_at,
    )


@router.get(
    "/{payment_id}",
    response_model=PaymentDetailResponse,
    responses={
        401: {"model": ErrorModel, "description": "X-API-Key validation failed."},
        404: {"model": ErrorModel, "description": "Payment not found."},
        422: {"model": ErrorModel, "description": "Invalid payment_id."},
        500: {"model": ErrorModel, "description": "Internal service error."},
    },
)
async def get_payment(
    payment_id: uuid.UUID,
    crud: Annotated[CRUDManager, Depends(get_crud_manager)],
) -> PaymentDetailResponse:
    """Return payment details."""

    logger.debug("GET /payments/{payment_id}", extra={"payment_id": str(payment_id)})
    payment = await crud.payments.get_or_404(payment_id)

    logger.debug(
        "Payment found", extra={"payment_id": str(payment.id), "status": payment.status}
    )
    return PaymentDetailResponse(
        payment_id=payment.id,
        amount=payment.amount,
        currency=Currency(payment.currency),
        description=payment.description,
        metadata=payment.metadata_,
        status=PaymentStatus(payment.status),
        idempotency_key=payment.idempotency_key,
        webhook_url=payment.webhook_url,
        created_at=payment.created_at,
        processed_at=payment.processed_at,
    )

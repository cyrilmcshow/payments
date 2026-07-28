from __future__ import annotations

import hashlib
import json
import logging

from app.broker.constants import PAYMENT_CREATED_EVENT, PAYMENTS_NEW_ROUTING_KEY
from app.crud.manager import CRUDManager
from app.enums import OutboxStatus, PaymentStatus
from app.exceptions.http import Http409Exception
from app.models.payment import Payment
from app.schemas import OutboxCreateDB, PaymentCreateDB
from app.schemas.payments import PaymentCreateRequest

logger = logging.getLogger(__name__)


def _idempotency_request_hash(payment_in: PaymentCreateRequest) -> str:
    payload = payment_in.model_dump(mode="json")
    payload_json = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), default=str
    )
    return hashlib.sha256(payload_json.encode("utf-8")).hexdigest()


class PaymentsService:
    """Service layer for payment operations."""

    @staticmethod
    async def create_payment(
        *,
        crud: CRUDManager,
        idempotency_key: str,
        payment_in: PaymentCreateRequest,
    ) -> Payment:
        """Create a payment and an outbox record idempotently."""

        logger.debug(
            "Creating payment",
            extra={
                "idempotency_key": idempotency_key,
                "amount": str(payment_in.amount),
                "currency": payment_in.currency.value,
            },
        )

        request_hash = _idempotency_request_hash(payment_in)
        payment, created = await crud.payments.create_if_idempotency_key_absent(
            PaymentCreateDB(
                amount=payment_in.amount,
                currency=payment_in.currency,
                description=payment_in.description,
                metadata=payment_in.metadata,
                status=PaymentStatus.pending,
                idempotency_key=idempotency_key,
                idempotency_request_hash=request_hash,
                webhook_url=payment_in.webhook_url,
            )
        )

        if not created:
            if payment.idempotency_request_hash != request_hash:
                logger.info(
                    "Idempotency-Key was already used with another request body",
                    extra={
                        "idempotency_key": idempotency_key,
                        "payment_id": str(payment.id),
                    },
                )
                raise Http409Exception(
                    message="Idempotency-Key was already used with another request",
                    payload={"payment_id": str(payment.id)},
                )

            logger.info(
                "Idempotency hit: payment already exists",
                extra={
                    "idempotency_key": idempotency_key,
                    "payment_id": str(payment.id),
                    "status": payment.status,
                },
            )
            return payment

        logger.info(
            "Payment created",
            extra={
                "payment_id": str(payment.id),
                "status": payment.status,
                "idempotency_key": idempotency_key,
            },
        )

        await crud.outbox.create(
            OutboxCreateDB(
                routing_key=PAYMENTS_NEW_ROUTING_KEY,
                event_type=PAYMENT_CREATED_EVENT,
                payload={
                    "payment_id": str(payment.id),
                    "idempotency_key": idempotency_key,
                },
                status=OutboxStatus.pending,
            )
        )

        logger.info(
            "Outbox record created for payment",
            extra={
                "payment_id": str(payment.id),
                "routing_key": PAYMENTS_NEW_ROUTING_KEY,
                "event_type": PAYMENT_CREATED_EVENT,
            },
        )

        return payment

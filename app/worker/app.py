from __future__ import annotations

import asyncio
import logging
import random
import uuid
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

import httpx
from faststream.middlewares.acknowledgement.config import AckPolicy
from faststream.rabbit import Channel, RabbitMessage
from sqlalchemy import select

from app.broker.broker import build_broker
from app.broker.constants import PAYMENTS_EXCHANGE, PAYMENTS_NEW_MAX_PROCESSING_ATTEMPTS
from app.broker.topology import RabbitTopology
from app.core.settings import app_settings
from app.db.session import async_session_maker
from app.enums import PaymentStatus
from app.models.payment import Payment

logger = logging.getLogger(__name__)

broker = build_broker()

HTTP_OK_MIN = HTTPStatus.OK
HTTP_OK_MAX_EXCLUSIVE = HTTPStatus.MULTIPLE_CHOICES
PAYMENT_GATEWAY_SUCCESS_RATE = 0.9
RETRY_ATTEMPT_HEADER = "x-payment-retry-attempt"
TERMINAL_PAYMENT_STATUSES = {
    PaymentStatus.succeeded,
    PaymentStatus.failed,
}


async def _send_webhook(
    url: str, payload: dict[str, Any], *, correlation_id: str | None
) -> None:
    """Send webhook with a single HTTP attempt."""

    async with httpx.AsyncClient(
        timeout=app_settings.webhook_timeout_seconds
    ) as client:
        resp = await client.post(url, json=payload)

    if HTTP_OK_MIN <= resp.status_code < HTTP_OK_MAX_EXCLUSIVE:
        logger.info(
            "Webhook delivered",
            extra={"url": url, "correlation_id": correlation_id},
        )
        return

    raise RuntimeError(f"Webhook failed: HTTP {resp.status_code}: {resp.text}")


def _should_succeed() -> bool:
    """Return success for 90% of calls."""

    return random.random() < PAYMENT_GATEWAY_SUCCESS_RATE  # noqa: S311


@broker.subscriber(
    RabbitTopology.main_queue,
    exchange=RabbitTopology.exchange,
    ack_policy=AckPolicy.MANUAL,
    channel=Channel(prefetch_count=app_settings.rabbit_prefetch_count),
)
async def handle_payment_created(
    payment_event: dict[str, Any], rabbit_message: RabbitMessage
) -> None:
    """Process payment event, update DB state, and send webhook."""

    payment_id_raw = payment_event.get("payment_id")
    payment_id: uuid.UUID | None
    if not payment_id_raw:
        await rabbit_message.reject(requeue=False)
        return
    try:
        payment_id = uuid.UUID(str(payment_id_raw))
    except Exception:  # noqa: BLE001
        await rabbit_message.reject(requeue=False)
        return

    raw_message = rabbit_message.raw_message
    correlation_id = getattr(raw_message, "correlation_id", None)

    try:
        webhook_url: str | None = None
        webhook_payload: dict[str, Any] | None = None

        async with async_session_maker() as session, session.begin():
            payment = (
                await session.execute(
                    select(Payment).where(Payment.id == payment_id).with_for_update()
                )
            ).scalar_one_or_none()

            if payment is None:
                logger.info(
                    "Payment not found, sending message to DLQ",
                    extra={
                        "payment_id": str(payment_id),
                        "correlation_id": correlation_id,
                    },
                )
                await _publish_to_dlq(
                    payment_event,
                    rabbit_message,
                    reason=f"Payment not found: {payment_id}",
                    attempts=1,
                )
                await rabbit_message.ack()
                return
            if (
                payment.processed_at is not None
                and payment.status in TERMINAL_PAYMENT_STATUSES
            ):
                webhook_url = payment.webhook_url
                webhook_payload = {
                    "payment_id": str(payment.id),
                    "status": payment.status,
                }
            else:
                # External gateway simulation: 2-5 seconds. The row lock prevents
                # duplicate messages from processing the same pending payment.
                await asyncio.sleep(
                    random.uniform(  # noqa: S311
                        app_settings.payment_gateway_min_delay_seconds,
                        app_settings.payment_gateway_max_delay_seconds,
                    )
                )

                if _should_succeed():
                    payment.status = PaymentStatus.succeeded
                else:
                    payment.status = PaymentStatus.failed

                payment.processed_at = datetime.now(UTC)
                webhook_url = payment.webhook_url
                webhook_payload = {
                    "payment_id": str(payment.id),
                    "status": payment.status,
                }
                logger.info(
                    "Payment processed",
                    extra={
                        "payment_id": str(payment.id),
                        "status": payment.status,
                        "correlation_id": correlation_id,
                    },
                )

        if webhook_url is None or webhook_payload is None:
            await rabbit_message.ack()
            return

        await _send_webhook(
            webhook_url,
            webhook_payload,
            correlation_id=correlation_id,
        )
    except Exception as exc:
        logger.exception(
            "Payment processing failed",
            extra={"payment_id": str(payment_id), "correlation_id": correlation_id},
        )
        await _handle_retry_or_dlq(payment_event, rabbit_message, reason=str(exc))
        return

    await rabbit_message.ack()


def _retry_attempt_from_headers(headers: dict[str, Any] | None) -> int:
    if not headers:
        return 0
    value = headers.get(RETRY_ATTEMPT_HEADER, 0)
    try:
        return max(int(value), 0)
    except (TypeError, ValueError):
        return 0


def _retry_headers(
    headers: dict[str, Any] | None, *, retry_attempt: int
) -> dict[str, Any]:
    retry_headers = dict(headers or {})
    retry_headers.pop("x-death", None)
    retry_headers[RETRY_ATTEMPT_HEADER] = retry_attempt
    return retry_headers


async def _publish_to_dlq(
    payment_event: dict[str, Any],
    rabbit_message: RabbitMessage,
    *,
    reason: str,
    attempts: int,
) -> None:
    raw_message = rabbit_message.raw_message
    headers = getattr(raw_message, "headers", None)
    correlation_id = getattr(raw_message, "correlation_id", None)

    await broker.publish(
        message={
            "message": payment_event,
            "reason": reason,
            "attempts": attempts,
        },
        exchange=PAYMENTS_EXCHANGE,
        routing_key=RabbitTopology.dlq_queue.routing_key,
        correlation_id=correlation_id,
        headers=_retry_headers(
            headers, retry_attempt=_retry_attempt_from_headers(headers)
        ),
        persist=True,
    )


async def _handle_retry_or_dlq(
    payment_event: dict[str, Any], rabbit_message: RabbitMessage, *, reason: str
) -> None:
    """Send the message to retry or DLQ after attempts are exhausted."""

    raw_message = rabbit_message.raw_message
    headers = getattr(raw_message, "headers", None)
    retry_attempt = _retry_attempt_from_headers(headers)
    current_processing_attempt = retry_attempt + 1
    correlation_id = getattr(raw_message, "correlation_id", None)

    if current_processing_attempt >= PAYMENTS_NEW_MAX_PROCESSING_ATTEMPTS:
        await _publish_to_dlq(
            payment_event,
            rabbit_message,
            reason=reason,
            attempts=current_processing_attempt,
        )
        await rabbit_message.ack()
        return

    next_retry_attempt = current_processing_attempt
    retry_queue = RabbitTopology.retry_queues[next_retry_attempt - 1]
    await broker.publish(
        message=payment_event,
        exchange=PAYMENTS_EXCHANGE,
        routing_key=retry_queue.routing_key,
        correlation_id=correlation_id,
        headers=_retry_headers(headers, retry_attempt=next_retry_attempt),
        persist=True,
    )
    await rabbit_message.ack()

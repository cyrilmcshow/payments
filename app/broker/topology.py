from __future__ import annotations

from faststream.rabbit import RabbitExchange, RabbitQueue
from faststream.rabbit.schemas.exchange import ExchangeType

from app.broker.constants import (
    PAYMENTS_EXCHANGE,
    PAYMENTS_NEW_DLQ_QUEUE,
    PAYMENTS_NEW_DLQ_ROUTING_KEY,
    PAYMENTS_NEW_MAX_PROCESSING_ATTEMPTS,
    PAYMENTS_NEW_QUEUE,
    PAYMENTS_NEW_RETRY_QUEUE_PREFIX,
    PAYMENTS_NEW_RETRY_ROUTING_KEY_PREFIX,
    PAYMENTS_NEW_ROUTING_KEY,
)
from app.core.settings import app_settings


def _retry_queue(retry_attempt: int) -> RabbitQueue:
    routing_key = f"{PAYMENTS_NEW_RETRY_ROUTING_KEY_PREFIX}.{retry_attempt}"
    return RabbitQueue(
        name=f"{PAYMENTS_NEW_RETRY_QUEUE_PREFIX}.{retry_attempt}",
        durable=True,
        routing_key=routing_key,
        arguments={
            "x-message-ttl": app_settings.rabbit_retry_ttl_ms
            * 2 ** (retry_attempt - 1),
            "x-dead-letter-exchange": PAYMENTS_EXCHANGE,
            "x-dead-letter-routing-key": PAYMENTS_NEW_ROUTING_KEY,
        },
    )


class RabbitTopology:
    """RabbitMQ exchange and queue topology for payments."""

    exchange = RabbitExchange(PAYMENTS_EXCHANGE, type=ExchangeType.DIRECT, durable=True)

    main_queue = RabbitQueue(
        name=PAYMENTS_NEW_QUEUE,
        durable=True,
        routing_key=PAYMENTS_NEW_ROUTING_KEY,
        arguments={
            "x-dead-letter-exchange": PAYMENTS_EXCHANGE,
            "x-dead-letter-routing-key": PAYMENTS_NEW_DLQ_ROUTING_KEY,
        },
    )

    retry_queues = tuple(
        _retry_queue(retry_attempt)
        for retry_attempt in range(1, PAYMENTS_NEW_MAX_PROCESSING_ATTEMPTS)
    )

    dlq_queue = RabbitQueue(
        name=PAYMENTS_NEW_DLQ_QUEUE,
        durable=True,
        routing_key=PAYMENTS_NEW_DLQ_ROUTING_KEY,
    )

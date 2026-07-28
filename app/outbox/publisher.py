from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta

from faststream.rabbit import RabbitBroker
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.broker.constants import PAYMENTS_EXCHANGE, PAYMENTS_NEW_ROUTING_KEY
from app.core.settings import app_settings
from app.crud.outbox import OutboxCRUD
from app.enums import OutboxStatus

logger = logging.getLogger(__name__)


class OutboxPublisher:
    """Publishes outbox events to RabbitMQ."""

    def __init__(self, session_maker: async_sessionmaker, broker: RabbitBroker) -> None:
        self._session_maker = session_maker
        self._broker = broker

    async def publish_once(self, *, limit: int = 1) -> int:
        """Publish one batch of outbox events.

        Returns the number of successfully published records.
        """

        now = datetime.now(UTC)

        async with self._session_maker() as session:
            crud = OutboxCRUD(session)
            events = await crud.claim_due_for_routing_key(
                routing_key=PAYMENTS_NEW_ROUTING_KEY, now=now, limit=limit
            )
            if not events:
                return 0

            processed = 0
            for event in events:
                try:
                    logger.debug(
                        "Publishing outbox event",
                        extra={
                            "outbox_id": str(event.id),
                            "routing_key": event.routing_key,
                        },
                    )
                    await self._broker.publish(
                        message=event.payload,
                        exchange=PAYMENTS_EXCHANGE,
                        routing_key=event.routing_key,
                        correlation_id=str(event.id),
                        persist=True,
                    )
                except Exception as exc:
                    event.attempts += 1
                    event.last_error = str(exc)
                    delay = min(
                        2 ** (event.attempts - 1),
                        app_settings.outbox_max_retry_delay_seconds,
                    )
                    event.next_attempt_at = now + timedelta(seconds=delay)
                    event.status = OutboxStatus.pending

                    logger.exception(
                        "Outbox publishing failed",
                        extra={
                            "outbox_id": str(event.id),
                            "attempts": event.attempts,
                            "next_attempt_at": event.next_attempt_at.isoformat(),
                        },
                    )
                else:
                    event.status = OutboxStatus.sent
                    event.sent_at = now
                    processed += 1
                    logger.info(
                        "Outbox event published",
                        extra={
                            "outbox_id": str(event.id),
                            "routing_key": event.routing_key,
                        },
                    )

            await session.commit()
            return processed

    async def run_forever(self, *, poll_interval_seconds: float = 1.0) -> None:
        """Continuously publish outbox events to RabbitMQ."""

        while True:
            processed = await self.publish_once(limit=1)
            if processed == 0:
                await asyncio.sleep(poll_interval_seconds)

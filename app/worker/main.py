from __future__ import annotations

import asyncio
import contextlib
import logging

from app.broker.setup import ensure_payments_topology
from app.core.settings import app_settings
from app.db.session import async_session_maker
from app.outbox.publisher import OutboxPublisher
from app.worker.app import broker

logger = logging.getLogger(__name__)


async def run_worker() -> None:
    """Run worker with outbox catch-up and payment consumer."""

    await broker.connect()
    await ensure_payments_topology(broker)

    publisher = OutboxPublisher(async_session_maker, broker)

    await broker.start()

    publish_task = asyncio.create_task(publisher.run_forever(), name="outbox-publisher")
    try:
        await publish_task
    finally:
        if not publish_task.done():
            publish_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await publish_task
        await asyncio.wait_for(
            broker.close(), timeout=app_settings.graceful_shutdown_timeout_seconds
        )


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()

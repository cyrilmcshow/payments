from __future__ import annotations

from faststream.rabbit import RabbitBroker

from app.broker.topology import RabbitTopology


async def ensure_payments_topology(broker: RabbitBroker) -> None:
    """Declare payment exchange, queues, and bindings."""

    exchange = await broker.declare_exchange(RabbitTopology.exchange)

    main = await broker.declare_queue(RabbitTopology.main_queue)
    await main.bind(exchange, routing_key=RabbitTopology.main_queue.routing_key)

    for retry_queue in RabbitTopology.retry_queues:
        retry = await broker.declare_queue(retry_queue)
        await retry.bind(exchange, routing_key=retry_queue.routing_key)

    dlq = await broker.declare_queue(RabbitTopology.dlq_queue)
    await dlq.bind(exchange, routing_key=RabbitTopology.dlq_queue.routing_key)

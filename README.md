## payments-service

Asynchronous payment processing service (FastAPI + PostgreSQL + RabbitMQ) with:
- idempotency via `Idempotency-Key`
- outbox pattern for guaranteed event publishing
- payment consumer with webhook delivery
- RabbitMQ retry/DLQ via DLX/TTL with exponential delay

## Docker Run

### Configuration

Docker Compose settings are stored in `.env.docker`. Ports can be changed there
as well, for example `API_PUBLIC_PORT` and `POSTGRES_PUBLIC_PORT`.

### Start

Recommended command, so Docker Compose always uses `.env.docker`:

```bash
make up
```

Stop:

```bash
make down
```

### Migrations

Migrations run in a separate `migrate` service and are a dependency of
`api` and `worker`. To apply them manually:

```bash
make migrate
```

## API

All API endpoints under `/api/v1` require `X-API-Key`.

### Create Payment

```bash
curl -X POST 'http://localhost:8000/api/v1/payments' \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: changeme' \
  -H 'Idempotency-Key: test-key-1' \
  -d '{
    "amount": "10.00",
    "currency": "RUB",
    "description": "test payment",
    "metadata": {"order_id": "123"},
    "webhook_url": "http://api:8000/webhook-test"
  }'
```

Response: `202 Accepted` with `payment_id`.

### Get Payment

```bash
curl 'http://localhost:8000/api/v1/payments/<payment_id>' \
  -H 'X-API-Key: changeme'
```

## RabbitMQ

- Exchange: `payments`
- Main queue: `payments.new`
- Retry queues (TTL): `payments.new.retry.1`, `payments.new.retry.2`
- DLQ: `payments.new.dlq`

`RABBIT_RETRY_TTL_MS` defines the base retry delay. Subsequent attempts use an
exponential delay from it: `base`, `base * 2`.

UI RabbitMQ Management: `http://localhost:15672` (guest/guest)

### Inspect DLQ

In the UI: **Queues and Streams** -> `payments.new.dlq` -> **Get messages**.

## Test Webhook

There is a test endpoint `POST /webhook-test` that simulates an unstable receiver:
- 90% returns `200`
- 10% returns `500`

This is useful for checking webhook retry/DLQ behavior.
In Docker, `webhook_url` must point to the `api` service, for example
`http://api:8000/webhook-test`; without Docker, use
`http://localhost:8000/webhook-test`.

Webhook notifications are delivered with at-least-once semantics. If the
consumer fails after sending the HTTP request but before `ack`ing the RabbitMQ
message, the client can receive the notification again. The client webhook
handler must be idempotent and deduplicate events, for example by `payment_id`.

## Local Run

```bash
uv run uvicorn app.server:app --reload
```

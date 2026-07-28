"""RabbitMQ constants for payment queues and routing keys."""

PAYMENTS_EXCHANGE = "payments"

PAYMENTS_NEW_QUEUE = "payments.new"
PAYMENTS_NEW_ROUTING_KEY = "payments.new"

PAYMENTS_NEW_MAX_PROCESSING_ATTEMPTS = 3
PAYMENTS_NEW_RETRY_QUEUE_PREFIX = "payments.new.retry"
PAYMENTS_NEW_RETRY_ROUTING_KEY_PREFIX = "payments.new.retry"

PAYMENTS_NEW_DLQ_QUEUE = "payments.new.dlq"
PAYMENTS_NEW_DLQ_ROUTING_KEY = "payments.new.dlq"

PAYMENT_CREATED_EVENT = "payment_created"

from __future__ import annotations

from enum import StrEnum, auto


class Currency(StrEnum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"


class PaymentStatus(StrEnum):
    pending = auto()
    succeeded = auto()
    failed = auto()


class OutboxStatus(StrEnum):
    pending = auto()
    sent = auto()
    failed = auto()

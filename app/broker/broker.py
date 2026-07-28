from __future__ import annotations

from faststream.rabbit import RabbitBroker

from app.api.deps.settings import get_settings


def build_broker() -> RabbitBroker:
    """Create RabbitBroker from application settings."""

    settings = get_settings()
    return RabbitBroker(str(settings.rabbit_url))

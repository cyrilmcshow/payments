from __future__ import annotations

import logging
import logging.config
from typing import ClassVar

from app.core.settings import Settings


class ExtraKeyValueFormatter(logging.Formatter):
    """Formatter that appends extra fields to the log message.

    This keeps `logger.info(..., extra={...})` visible in console logs.
    """

    _skip: ClassVar[set[str]] = {
        "name",
        "msg",
        "args",
        "levelname",
        "levelno",
        "pathname",
        "filename",
        "module",
        "exc_info",
        "exc_text",
        "stack_info",
        "lineno",
        "funcName",
        "created",
        "msecs",
        "relativeCreated",
        "thread",
        "threadName",
        "processName",
        "process",
        "message",
        "asctime",
    }

    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        extras = {
            k: v
            for k, v in record.__dict__.items()
            if k not in self._skip and not k.startswith("_")
        }
        if not extras:
            return base
        extra_str = " ".join(f"{k}={extras[k]!r}" for k in sorted(extras.keys()))
        return f"{base} | {extra_str}"


def setup_logging(settings: Settings) -> None:
    effective_level = "DEBUG" if settings.debug else settings.log_level
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "()": "app.core.logging.ExtraKeyValueFormatter",
                    "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                    "level": effective_level,
                }
            },
            "root": {
                "handlers": ["console"],
                "level": effective_level,
            },
        }
    )

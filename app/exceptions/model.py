from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.exceptions.http import Http404Exception


@dataclass(frozen=True, slots=True)
class NotFoundPayload:
    class_name: str
    value: Any | None = None


class ModelNotFoundError(Http404Exception):
    def __init__(self, payload: NotFoundPayload) -> None:
        super().__init__(
            message=f"{payload.class_name} not found",
            payload={"class_name": payload.class_name, "value": payload.value},
        )

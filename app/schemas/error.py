from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ErrorModel(BaseModel):
    status: int
    message: str
    payload: Any | None = None

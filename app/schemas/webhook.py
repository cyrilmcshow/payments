from __future__ import annotations

from pydantic import BaseModel


class WebhookTestResponse(BaseModel):
    ok: bool

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header

from app.api.deps.settings import get_settings
from app.core.settings import Settings
from app.exceptions.http import Http401Exception


async def require_api_key(
    settings: Annotated[Settings, Depends(get_settings)],
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    """Validate `X-API-Key` for protected endpoints."""

    if x_api_key is None or x_api_key != settings.api_key:
        raise Http401Exception(message="Invalid API key", payload=None)

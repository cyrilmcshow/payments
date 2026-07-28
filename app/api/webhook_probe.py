from __future__ import annotations

import logging
import random

from fastapi import APIRouter, Request, Response, status

from app.schemas import WebhookTestResponse

logger = logging.getLogger(__name__)
router = APIRouter()

FAILURE_RATE = 0.1


@router.post(
    "/webhook-test",
    status_code=status.HTTP_200_OK,
    response_model=WebhookTestResponse,
)
async def webhook_test(
    request: Request, response: Response
) -> WebhookTestResponse:
    """Test webhook endpoint.

    Logs the incoming payload and simulates an unstable receiver:
    90% success (200), 10% failure (500).
    """

    try:
        payload = await request.json()
    except Exception:  # noqa: BLE001
        payload = {"_raw": (await request.body()).decode("utf-8", errors="replace")}

    # 90% success / 10% failure for webhook retry testing.
    if random.random() >= 1.0 - FAILURE_RATE:  # noqa: S311
        logger.warning("Webhook test failed", extra={"payload": payload})
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return WebhookTestResponse(ok=False)

    logger.info("Webhook test received", extra={"payload": payload})
    return WebhookTestResponse(ok=True)

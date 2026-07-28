from fastapi import APIRouter

from app.api import v1
from app.api.webhook_probe import router as webhook_test_router

api_router = APIRouter()
api_router.include_router(v1.api_router, prefix="/api/v1")
api_router.include_router(webhook_test_router, tags=["webhook-test"])

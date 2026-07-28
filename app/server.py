from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.api.urls import api_router
from app.core.logging import setup_logging
from app.core.settings import app_settings
from app.db.session import engine
from app.exceptions.handlers import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    del app
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    try:
        yield
    finally:
        await engine.dispose()


def create_app() -> FastAPI:
    setup_logging(app_settings)

    app = FastAPI(title=app_settings.app_name, lifespan=lifespan)
    app.include_router(api_router)
    register_exception_handlers(app)
    return app


app = create_app()

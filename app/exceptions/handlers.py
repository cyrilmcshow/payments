from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas import ErrorModel

logger = logging.getLogger(__name__)


def _as_error_model(*, status_code: int, detail: Any) -> ErrorModel:
    if isinstance(detail, dict) and {"status", "message"}.issubset(detail.keys()):
        return ErrorModel.model_validate(detail)
    if isinstance(detail, ErrorModel):
        return detail
    if isinstance(detail, str):
        return ErrorModel(status=status_code, message=detail, payload=None)
    return ErrorModel(status=status_code, message="Request failed", payload=detail)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        del request
        err = _as_error_model(status_code=exc.status_code, detail=exc.detail)
        return JSONResponse(
            status_code=exc.status_code, content=err.model_dump(mode="json")
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        del request
        err = ErrorModel(
            status=422,
            message="Validation error",
            payload={"errors": exc.errors()},
        )
        return JSONResponse(status_code=422, content=err.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        del exc
        logger.exception("Unhandled error", extra={"path": str(request.url.path)})
        err = ErrorModel(status=500, message="Internal server error", payload=None)
        return JSONResponse(status_code=500, content=err.model_dump(mode="json"))

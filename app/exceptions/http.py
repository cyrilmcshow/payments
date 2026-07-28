from __future__ import annotations

from http import HTTPStatus
from typing import Any

from fastapi import HTTPException, status

from app.schemas import ErrorModel


class BaseHttpException(HTTPException):
    status_code = status.HTTP_418_IM_A_TEAPOT

    def __init__(
        self,
        *,
        message: str | None = None,
        payload: Any | None = None,
        detail: Any | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        if detail is None:
            if message is None:
                try:
                    message = HTTPStatus(self.status_code).phrase
                except ValueError:
                    message = "Error"
            detail = ErrorModel(
                status=self.status_code, message=message, payload=payload
            ).model_dump(mode="json")
        super().__init__(status_code=self.status_code, detail=detail, headers=headers)


class Http307Exception(BaseHttpException):
    status_code = status.HTTP_307_TEMPORARY_REDIRECT


class Http400Exception(BaseHttpException):
    status_code = status.HTTP_400_BAD_REQUEST


class Http401Exception(BaseHttpException):
    status_code = status.HTTP_401_UNAUTHORIZED


class Http403Exception(BaseHttpException):
    status_code = status.HTTP_403_FORBIDDEN


class Http404Exception(BaseHttpException):
    status_code = status.HTTP_404_NOT_FOUND


class Http409Exception(BaseHttpException):
    status_code = status.HTTP_409_CONFLICT


class Http523Exception(BaseHttpException):
    status_code = 523

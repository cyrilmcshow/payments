from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar

from pydantic import BaseModel
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base
from app.exceptions.model import ModelNotFoundError, NotFoundPayload

ModelT = TypeVar("ModelT", bound=Base)


class CRUDBase[ModelT]:
    """Base CRUD operations for a model.

    This is a thin wrapper around SQLAlchemy `AsyncSession`:
    - it does not call `commit`; commit/rollback belongs to the upper layer,
    - it calls `flush` in `create` to get the primary key without committing.
    """

    def __init__(self, session: AsyncSession, model: type[ModelT]) -> None:
        """Create CRUD helper for a model."""

        self.session = session
        self.model = model

    async def get(self, obj_id: Any) -> ModelT | None:
        """Get a record by primary key."""

        return await self.session.get(self.model, obj_id)

    async def get_or_404(self, obj_id: Any) -> ModelT:
        """Get a record by primary key or raise 404."""

        obj = await self.get(obj_id)
        if obj is None:
            raise ModelNotFoundError(
                NotFoundPayload(class_name=self.model.__name__, value=str(obj_id))
            )
        return obj

    async def get_list(self, *, offset: int = 0, limit: int = 100) -> Sequence[ModelT]:
        """Get records with offset/limit pagination."""

        stmt: Select[tuple[ModelT]] = select(self.model).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, obj_in: BaseModel | dict[str, Any]) -> ModelT:
        """Create a record and return the ORM object.

        Calls `flush` so the object gets a primary key without committing.
        """

        data = (
            obj_in.model_dump(mode="json") if isinstance(obj_in, BaseModel) else obj_in
        )
        db_obj = self.model(**data)
        self.session.add(db_obj)
        await self.session.flush()
        return db_obj

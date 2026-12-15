from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class AbstractRepository(ABC):
    @abstractmethod
    async def get_one_or_none(self, **filter_by) -> Any | None: ...

    @abstractmethod
    async def get_all(self, **filter_by) -> list[Any]: ...

    @abstractmethod
    async def create(self, **data) -> Any: ...

    @abstractmethod
    async def update(self, pk: Any, **data) -> Any | None: ...

    @abstractmethod
    async def delete(self, **filter_by) -> None: ...


class SQLAlchemyRepository(AbstractRepository, Generic[ModelType]):
    """Core SQL CRUD; transactions are committed by the service layer."""

    def __init__(self, model: type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def get_one_or_none(self, **filter_by) -> ModelType | None:
        stmt = select(self.model).filter_by(**filter_by)
        return await self.session.scalar(stmt)

    async def get_all(self, **filter_by) -> list[ModelType]:
        result = await self.session.scalars(select(self.model).filter_by(**filter_by))
        return list(result.all())

    async def create(self, **data) -> ModelType:
        stmt = insert(self.model).values(**data).returning(self.model)
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def update(self, pk: Any, **data) -> ModelType | None:
        stmt = (
            update(self.model)
            .where(self.model.id == pk)
            .values(**data)
            .returning(self.model)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete(self, **filter_by) -> None:
        await self.session.execute(delete(self.model).filter_by(**filter_by))

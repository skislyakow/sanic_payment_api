from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.core.config import settings

async_engine = create_async_engine(
    settings.database_url_asyncpg,
    echo=settings.SQL_ECHO,
)

async_session_maker = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Declarative base with a common primary key for all models."""

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

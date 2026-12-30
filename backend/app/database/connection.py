"""
Database connection and session factory for CallDesk AI.

Uses SQLAlchemy 2.0 async engine with the asyncpg driver.
Connection string format: postgresql+asyncpg://user:password@host:port/database

The DATABASE_URL is loaded from settings (backend/.env).
Never hard-code credentials in this file.
"""
from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def _make_engine(database_url: str):
    """Create the SQLAlchemy async engine. Called once at startup."""
    return create_async_engine(
        database_url,
        # Keep a small pool for the prototype; increase for production
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,         # verify connections before checkout
        pool_recycle=300,           # recycle connections every 5 minutes
        echo=False,                 # set True for SQL query logging in dev
    )


def _make_session_factory(engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,     # keep attributes accessible after commit
        autocommit=False,
        autoflush=False,
    )


# ---------------------------------------------------------------------------
# Lazily initialised singletons
# These are set by init_db() on application startup and used by get_db().
# ---------------------------------------------------------------------------
_engine = None
_AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None


def init_db(database_url: str) -> None:
    """
    Initialise the database engine and session factory.
    Call this once at application startup (from main.py lifespan).
    """
    global _engine, _AsyncSessionLocal
    _engine = _make_engine(database_url)
    _AsyncSessionLocal = _make_session_factory(_engine)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields a database session per request.

    Usage in a route:
        async def my_route(db: DbSession) -> ...:
            result = await db.execute(...)

    The session is committed on success and rolled back on exception,
    then closed in the finally block.
    """
    if _AsyncSessionLocal is None:
        raise RuntimeError(
            "Database not initialised. Call init_db() before handling requests."
        )
    async with _AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ---------------------------------------------------------------------------
# Type alias for use in route signatures
# ---------------------------------------------------------------------------
DbSession = Annotated[AsyncSession, Depends(get_db)]

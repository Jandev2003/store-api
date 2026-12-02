"""Fábricas de motor y sesiones asíncronas de SQLAlchemy para PostgreSQL."""

from sqlalchemy import NullPool, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import Settings


def _build_connect_args(
    settings: Settings,
    database_url: str,
) -> dict[str, object]:
    """Construye `connect_args` específicos para el driver `asyncpg`."""
    connect_args: dict[str, object] = {}

    ssl_mode = settings.resolve_database_ssl_mode(database_url)
    if ssl_mode is not None:
        connect_args["ssl"] = ssl_mode

    return connect_args


def create_engine(
    settings: Settings,
    *,
    database_url: str | None = None,
    use_null_pool: bool = False,
) -> AsyncEngine:
    """Crea un `AsyncEngine` configurado para PostgreSQL con `asyncpg`.

    Args:
        settings: Configuración de la aplicación con parámetros del pool.
        database_url: URL alternativa (útil para tests con Testcontainers).
            Si se omite, se utiliza `settings.database_url`.
        use_null_pool: Si es `True`, desactiva el pool persistente mediante
            `NullPool` (recomendado para comandos CLI de corta duración o
            pruebas que crean un bucle de eventos por caso).
    """
    target_url = database_url or settings.database_url
    connect_args = _build_connect_args(settings, target_url)

    if use_null_pool:
        return create_async_engine(
            target_url,
            echo=settings.database_echo,
            poolclass=NullPool,
            connect_args=connect_args,
        )

    return create_async_engine(
        target_url,
        echo=settings.database_echo,
        pool_pre_ping=True,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_timeout=settings.database_pool_timeout,
        pool_recycle=settings.database_pool_recycle,
        connect_args=connect_args,
    )


def create_session_factory(
    engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    """Crea un `async_sessionmaker` listo para inyectarse en la Unit of Work."""
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )


async def check_database_connection(engine: AsyncEngine) -> None:
    """Ejecuta una consulta mínima para verificar conectividad con PostgreSQL."""
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))

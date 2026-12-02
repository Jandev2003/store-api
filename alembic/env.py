"""Entorno de ejecución de Alembic para migraciones asíncronas con SQLAlchemy."""

import asyncio
from logging.config import fileConfig

from sqlalchemy.engine import Connection

from alembic import context

# Importar desde `models` asegura que todos los modelos ORM se registren en
# `Base.metadata` antes de evaluar `target_metadata`.
from app.adapters.outbound.persistence.database import create_engine
from app.adapters.outbound.persistence.models import Base
from app.config import Settings, get_settings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _resolve_database_url(settings: Settings) -> str:
    """Devuelve la URL de conexión priorizando un override explícito en Alembic.

    Si `sqlalchemy.url` fue configurada programáticamente (por ejemplo, desde
    `scripts/verify_migrations.py` con Testcontainers), se respeta ese valor;
    en caso contrario se usa `settings.database_url`.
    """
    configured_url = config.get_main_option("sqlalchemy.url")
    if configured_url:
        return configured_url
    return settings.database_url


def run_migrations_offline() -> None:
    """Ejecuta migraciones en modo offline emitiendo SQL sin abrir conexión."""
    url = _resolve_database_url(get_settings())
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Configura el contexto de Alembic y aplica las migraciones en una transacción."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Crea un motor asíncrono con `NullPool` y ejecuta las migraciones."""
    settings = get_settings()
    database_url = _resolve_database_url(settings)
    connectable = create_engine(
        settings,
        database_url=database_url,
        use_null_pool=True,
    )

    try:
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await connectable.dispose()


def run_migrations_online() -> None:
    """Ejecuta migraciones en modo online sobre el motor asíncrono."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

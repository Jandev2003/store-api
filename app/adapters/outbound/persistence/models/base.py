"""Base declarativa, convenciones de nombres y mixins comunes para modelos ORM."""

from datetime import datetime
from typing import Any, ClassVar
from uuid import UUID, uuid7

from sqlalchemy import DateTime, MetaData, Uuid, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Nombres deterministas para índices y restricciones generados por SQLAlchemy/Alembic.
NAMING_CONVENTION: dict[str, str] = {
    "ix": "idx_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "chk_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Clase base declarativa compartida por todos los modelos ORM."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map: ClassVar[dict[type[Any], Any]] = {
        datetime: DateTime(timezone=True),
        UUID: Uuid(as_uuid=True),
    }


class UUIDPrimaryKeyMixin:
    """Clave primaria UUIDv7 generada en Python 3.15 y con default nativo en PostgreSQL 18."""

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid7,
        server_default=func.uuidv7(),
        sort_order=-10,
    )


class CreatedAtMixin:
    """Columna `created_at` (`TIMESTAMPTZ`) asignada por defecto en PostgreSQL."""

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        sort_order=10,
    )


class UpdatedAtMixin:
    """Columna `updated_at` (`TIMESTAMPTZ`) con actualización en ORM y default en PostgreSQL."""

    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        onupdate=func.now(),
        sort_order=20,
    )


class TimestampMixin(CreatedAtMixin, UpdatedAtMixin):
    """Combina `created_at` y `updated_at` para tablas con historial de modificaciones."""

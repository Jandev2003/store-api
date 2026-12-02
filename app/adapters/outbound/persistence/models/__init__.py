"""Modelos ORM de persistencia.

Importar los modelos en este paquete garantiza que todas las tablas queden
registradas en `Base.metadata` cuando Alembic carga `target_metadata`.
"""

from app.adapters.outbound.persistence.models.base import (
    NAMING_CONVENTION,
    Base,
    CreatedAtMixin,
    TimestampMixin,
    UpdatedAtMixin,
    UUIDPrimaryKeyMixin,
)

__all__ = [
    "NAMING_CONVENTION",
    "Base",
    "CreatedAtMixin",
    "TimestampMixin",
    "UUIDPrimaryKeyMixin",
    "UpdatedAtMixin",
]

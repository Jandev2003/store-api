"""Pruebas unitarias para la validación de configuración en `app.config`."""

import pytest
from pydantic import ValidationError

from app.config import DEFAULT_DATABASE_URL, Environment, Settings

NON_DEFAULT_DATABASE_URL = (
    "postgresql+asyncpg://prod_user:super_secret@db.internal:5432/store_api"
)
VALID_PRODUCTION_JWT_SECRET = "s" * 32


@pytest.mark.parametrize("environment", ["development", "test"])
def test_default_database_url_allowed_in_local_environments(
    environment: Environment,
) -> None:
    """Permite `DEFAULT_DATABASE_URL` en `development` y `test`."""
    settings = Settings(_env_file=None, environment=environment)

    assert settings.database_url == DEFAULT_DATABASE_URL


def test_default_database_url_rejected_in_production() -> None:
    """Rechaza `DEFAULT_DATABASE_URL` en `production`."""
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(
            _env_file=None,
            environment="production",
            jwt_secret_key=VALID_PRODUCTION_JWT_SECRET,
            google_cloud_project="store-api-prod",
        )


def test_production_accepts_explicit_database_url_and_secrets() -> None:
    """Permite arrancar en `production` con `DATABASE_URL`, JWT y proyecto GCP válidos."""
    settings = Settings(
        _env_file=None,
        environment="production",
        database_url=NON_DEFAULT_DATABASE_URL,
        jwt_secret_key=VALID_PRODUCTION_JWT_SECRET,
        google_cloud_project="store-api-prod",
    )

    assert settings.database_url == NON_DEFAULT_DATABASE_URL

"""Configuración centralizada de la aplicación cargada desde variables de entorno."""

from functools import lru_cache
from typing import Literal, Self
from urllib.parse import parse_qs, urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

type Environment = Literal["development", "production", "test"]
type DatabaseSslMode = Literal[
    "disable",
    "allow",
    "prefer",
    "require",
    "verify-ca",
    "verify-full",
]

DEFAULT_DATABASE_URL = "postgresql+asyncpg://store:store@127.0.0.1:5432/store_api_dev"
DEFAULT_JWT_SECRET_KEY = "change-me-in-production"
MIN_PRODUCTION_JWT_SECRET_LENGTH = 32
DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"


def _uses_unix_socket(database_url: str) -> bool:
    """Indica si la URL apunta a un Unix socket (ej. Cloud SQL Auth Proxy)."""
    query_hosts = parse_qs(urlsplit(database_url).query).get("host", [])
    return any(host.startswith("/") for host in query_hosts)


class Settings(BaseSettings):
    """Parámetros de configuración de Store API.

    Carga valores desde variables de entorno y opcionalmente desde un archivo
    `.env` en la raíz del proyecto.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Aplicación
    app_name: str = "Store API"
    environment: Environment = "development"
    debug: bool = False
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
        ]
    )

    # Base de datos (PostgreSQL 18 + SQLAlchemy asyncio / asyncpg)
    database_url: str = DEFAULT_DATABASE_URL
    database_ssl_mode: DatabaseSslMode | None = None
    database_echo: bool = False
    database_pool_size: int = Field(default=5, ge=1)
    database_max_overflow: int = Field(default=10, ge=0)
    database_pool_timeout: int = Field(default=30, ge=1)
    database_pool_recycle: int = Field(default=1800, ge=60)

    # Autenticación JWT
    jwt_secret_key: SecretStr = Field(default=SecretStr(DEFAULT_JWT_SECRET_KEY))
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = Field(default=60, ge=1)

    # Google Cloud (compartido por Cloud Storage y Gemini Enterprise Agent Platform)
    google_cloud_project: str | None = None
    google_cloud_location: str = "global"

    # Google Cloud Storage
    gcs_bucket_name: str | None = None
    gcs_public_base_url: str | None = None

    # Gemini API on Gemini Enterprise Agent Platform (google-genai)
    # Coincide con las variables oficiales del SDK: GOOGLE_GENAI_USE_ENTERPRISE,
    # GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION y GOOGLE_GENAI_API_VERSION.
    google_genai_use_enterprise: bool = True
    google_genai_api_version: str | None = None
    gemini_default_model: str = DEFAULT_GEMINI_MODEL

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        """Exige el driver asíncrono `postgresql+asyncpg://` en la URL de conexión."""
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError(
                "DATABASE_URL debe usar el esquema 'postgresql+asyncpg://'."
            )
        return value

    @model_validator(mode="after")
    def validate_production_settings(self) -> Self:
        """Impide arrancar en producción con configuración o secretos inseguros."""
        if self.environment != "production":
            return self

        if self.database_url == DEFAULT_DATABASE_URL:
            raise ValueError(
                "DATABASE_URL no puede usar el valor por defecto de desarrollo "
                "en producción."
            )

        secret_value = self.jwt_secret_key.get_secret_value()
        if (
            secret_value == DEFAULT_JWT_SECRET_KEY
            or len(secret_value) < MIN_PRODUCTION_JWT_SECRET_LENGTH
        ):
            raise ValueError(
                "JWT_SECRET_KEY debe configurarse con al menos "
                f"{MIN_PRODUCTION_JWT_SECRET_LENGTH} caracteres en producción."
            )

        if self.google_genai_use_enterprise and not self.google_cloud_project:
            raise ValueError(
                "GOOGLE_CLOUD_PROJECT es obligatorio en producción cuando "
                "GOOGLE_GENAI_USE_ENTERPRISE está habilitado."
            )

        return self

    def resolve_database_ssl_mode(
        self,
        database_url: str | None = None,
    ) -> DatabaseSslMode | None:
        """Resuelve el modo SSL efectivo para `asyncpg`.

        - Si `DATABASE_SSL_MODE` se configura explícitamente, siempre tiene prioridad.
        - Si la URL usa Unix socket (Cloud Run + Cloud SQL Auth Proxy en `/cloudsql/...`),
          devuelve `None` porque el proxy ya cifra el túnel con mTLS y el socket
          local no habla TLS.
        - En `production` sobre TCP (ej. IP privada/pública de Cloud SQL),
          exige TLS (`require`) por defecto.
        """
        if self.database_ssl_mode is not None:
            return self.database_ssl_mode

        target_url = database_url or self.database_url
        if _uses_unix_socket(target_url):
            return None

        if self.environment == "production":
            return "require"

        return None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve la instancia cacheada de configuración de la aplicación."""
    return Settings()

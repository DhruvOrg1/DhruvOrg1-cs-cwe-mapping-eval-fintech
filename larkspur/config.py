"""Application settings, loaded from the environment.

Every secret is a ``SecretStr`` so it is never printed by accident in logs,
reprs or error messages. Values come from environment variables prefixed with
``LARKSPUR_`` (see ``.env.example``).
"""
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="LARKSPUR_", extra="ignore")

    environment: str = "local"

    database_url: SecretStr
    db_pool_size: int = 10
    db_max_overflow: int = 5

    mongo_url: SecretStr
    mongo_database: str = "larkspur_audit"

    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    max_failed_logins: int = 5
    lockout_minutes: int = 30

    card_token_key: SecretStr
    kyc_webhook_secret: SecretStr

    psp_base_url: str = "https://psp.example-acquirer.com/v1"
    psp_api_key: SecretStr

    fx_provider_base_url: str = "https://fx.example-provider.com/v2"
    fx_provider_api_key: SecretStr
    http_timeout_seconds: float = 10.0
    http_max_retries: int = 3

    export_page_size: int = 1000
    max_export_rows: int = 250_000
    statement_dir: str = "/var/lib/larkspur/statements"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()

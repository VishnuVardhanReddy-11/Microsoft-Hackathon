from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from environment variables (see .env.example)."""

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173"

    jwt_secret: SecretStr = SecretStr("change-me")
    jwt_expire_minutes: int = Field(60, gt=0, le=1440)
    jwt_issuer: str = "opsrecall"
    auth_rate_limit: str = "10/minute"  # per client IP, applied to register/login

    database_url: str = "postgresql+psycopg://opsrecall:opsrecall@localhost:5432/opsrecall"

    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: float = Field(60, gt=0)

    hindsight_base_url: str = "http://localhost:8888"
    hindsight_api_key: SecretStr = SecretStr("")
    hindsight_timeout_seconds: float = Field(60, gt=0)

    @field_validator("log_level")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    def assert_valid_secrets(self) -> None:
        secret = self.jwt_secret.get_secret_value()
        if len(secret) < 32 or secret == "change-me":
            raise RuntimeError(
                "JWT_SECRET must be at least 32 characters. Generate one with: "
                'python -c "import secrets; print(secrets.token_urlsafe(48))"'
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()

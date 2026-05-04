from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Sistema de Citas Medicas"
    api_prefix: str = "/api"
    secret_key: str = "change-this-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 240

    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/citas_medicas"
    redis_url: str = "redis://redis:6379/0"

    clinical_encryption_key: str = Field(
        default="oJIDcL2H9PkprPwQUvd0pblFvrru9-rOt27Tkt4TdvM="
    )

    doctor_username: str = "doctor"
    doctor_password: str = "Doctor123*"
    doctor_full_name: str = "Doctor Administrador"
    doctor_email: str = "doctor@consultorio.local"

    cors_origins: str = "*"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def cors_origins_list(self) -> list[str]:
        if self.cors_origins == "*":
            return ["*"]
        return [value.strip() for value in self.cors_origins.split(",") if value.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    app_name: str = "ScriptSense Academic Writing Platform"
    environment: str = "development"
    database_url: str = "sqlite:///./scriptsense.db"
    jwt_secret: str = "development-only-secret-change-this-value"
    access_token_expire_minutes: int = 1440
    cors_origins: str = "http://localhost:5173"
    upload_dir: Path = Path("uploads")
    model_path: Path = Path("model_artifacts/ai_detector.joblib")
    max_file_size_mb: int = 12

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [value.strip() for value in self.cors_origins.split(",") if value.strip()]

    @field_validator("upload_dir", "model_path", mode="after")
    @classmethod
    def absolute_path(cls, value: Path) -> Path:
        return value if value.is_absolute() else BACKEND_DIR / value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    MONGO_URI: str = "mongodb://localhost:27017/scriptsense"
    JWT_SECRET: str = "replace_this_with_a_long_random_string"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    MAX_FILE_SIZE_MB: int = 10
    UPLOAD_DIR: str = "uploads"
    REPORT_DIR: str = "reports"
    MODEL_DIR: str = "trained_models"
    TRANSFORMER_MODEL: str = "Hello-SimpleAI/chatgpt-detector-roberta"
    PERPLEXITY_MODEL: str = "gpt2"
    CORS_ORIGIN: str = "http://localhost:5173"
    ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.REPORT_DIR, exist_ok=True)
os.makedirs(settings.MODEL_DIR, exist_ok=True)

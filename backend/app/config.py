from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://clip:clip@localhost:5432/clipfactory"
    redis_url: str = "redis://localhost:6379/0"

    storage_dir: Path = Path("storage")
    frontend_dir: Path = Path("frontend")

    whisper_model: str = "small"
    whisper_device: str = "auto"
    whisper_compute_type: str = "auto"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    cartoon_engine: str = "pillow"

    yt_dlp_cookies: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    app_name: str = "ClaimFlow MVP - Module 2"
    api_prefix: str = "/api/v1"
    data_dir: Path = BASE_DIR / "data"
    upload_dir: Path = BASE_DIR / "uploads"
    max_file_size_mb: int = 5
    max_files_per_claim: int = 8
    frontend_origin: str = "http://localhost:5173"
    dev_auth_bypass: bool = True
    jwt_secret: str = "change-this-before-team-integration"
    jwt_algorithm: str = "HS256"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)

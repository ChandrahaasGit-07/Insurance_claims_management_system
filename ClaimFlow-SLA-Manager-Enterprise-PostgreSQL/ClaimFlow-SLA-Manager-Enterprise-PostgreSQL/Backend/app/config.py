import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"
UPLOAD_DIR = BASE_DIR.parent / "uploads"

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "claimflow-super-secret-key-change-this")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10"))


class Settings(BaseSettings):
    app_name: str = "ClaimFlow MVP"
    api_prefix: str = "/api/v1"
    data_dir: Path = DATA_DIR
    upload_dir: Path = UPLOAD_DIR
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/claimflow"
    max_file_size_mb: int = 5
    max_files_per_claim: int = 8
    frontend_origin: str = "http://localhost:5173"
    email_enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    email_from: str = ""
    smtp_use_ssl: bool = False
    smtp_use_starttls: bool = True
    smtp_timeout_seconds: int = 15
    sla_days: int = 7
    sla_warning_hours: int = 24
    manager_sla_days: int = 3
    sla_worker_interval_seconds: int = 60
    jwt_secret: str = JWT_SECRET_KEY
    jwt_algorithm: str = JWT_ALGORITHM

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)

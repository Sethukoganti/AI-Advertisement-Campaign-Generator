import json
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
FAISS_DIR = DATA_DIR / "faiss"


def _load_brand_config() -> dict:
    config_path = ROOT_DIR / "atelier.config.json"
    if config_path.exists():
        return json.loads(config_path.read_text(encoding="utf-8"))
    return {"appName": "Atelier", "tagline": "AI Campaign Studio", "defaultCurrency": "INR"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_DIR / ".env"), str(ROOT_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "atelier"

    jwt_secret: str = "dev-secret-change-in-production-min-32-chars"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_bytes: int = 10 * 1024 * 1024
    rate_limit_per_minute: int = 120

    text_provider: str = "mock"
    text_fallback_provider: str = ""
    embedding_provider: str = "mock"
    image_provider: str = "mock"

    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "text-embedding-004"
    gemini_image_model: str = ""

    groq_api_key: str = ""
    groq_text_model: str = "llama-3.3-70b-versatile"
    groq_timeout_seconds: float = 30.0
    groq_max_retries: int = 3

    hf_token: str = ""
    hf_image_model: str = "black-forest-labs/FLUX.1-schnell"

    background_removal_enabled: bool = True
    background_removal_model: str = "u2net"

    tts_enabled: bool = True
    tts_provider: str = "edge"

    langfuse_enabled: bool = False
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    prometheus_enabled: bool = True
    prometheus_bearer_token: str = ""
    @property
    def app_name(self) -> str:
        return _load_brand_config().get("appName", "Atelier")

    @property
    def default_currency(self) -> str:
        return _load_brand_config().get("defaultCurrency", "INR")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    FAISS_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()

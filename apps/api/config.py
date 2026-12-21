from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_env: str = "development"
    google_places_api_key: str = ""
    database_url: str = "postgresql://shorecast:shorecast_secret@localhost:5432/shorecast"
    redis_url: str = "redis://localhost:6379"
    groq_api_key: str = ""
    jwt_secret: str = "shorecast_dev_secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    allowed_origins: str = "http://localhost:3000,http://localhost:3001"
    persistence: str = "auto"
    shorecast_data_dir: str = ""
    sentinel_embedded: bool = True
    sentinel_interval_seconds: int = 600
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 120
    rate_limit_chat_per_minute: int = 20
    log_json: bool = False
    suitability_wave_weight: float = 0.35
    suitability_uv_weight: float = 0.20
    suitability_tide_weight: float = 0.25
    suitability_alert_weight: float = 0.20

    class Config:
        env_file = ".env"
        extra = "ignore"

    def origin_list(self) -> list[str]:
        raw = (self.allowed_origins or "").strip()
        if raw.startswith("["):
            try:
                import json
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except json.JSONDecodeError:
                raw = raw.strip("[]")
        return [item.strip().strip("\"'") for item in raw.split(",") if item.strip().strip("\"'")]


@lru_cache
def get_settings() -> Settings:
    return Settings()

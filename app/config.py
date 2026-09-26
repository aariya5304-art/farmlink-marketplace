"""
Application configuration.

All configuration is read from environment variables (see .env.example).
Never hard-code secrets here.
"""
from functools import lru_cache
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/farm_marketplace"

    # Auth
    jwt_secret_key: str = "change-this-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Third-party services (optional). The app must degrade gracefully into
    # a documented mock/dev mode when these are not configured, rather than
    # pretending they are.
    stripe_secret_key: Optional[str] = None
    stripe_publishable_key: Optional[str] = None
    openrouteservice_api_key: Optional[str] = None

    # Matching engine
    matching_radius_km: float = 50.0

    # Delivery pricing
    delivery_base_fee: float = 100.0
    delivery_per_km: float = 10.0

    # CORS
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def stripe_configured(self) -> bool:
        return bool(self.stripe_secret_key)

    @property
    def routing_configured(self) -> bool:
        return bool(self.openrouteservice_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()

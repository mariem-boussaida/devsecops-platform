"""Configuration de l'application, lue depuis les variables d'environnement (.env)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DevSecOps Task API"
    app_version: str = "1.0.0"
    environment: str = "development"

    # Base de données : PostgreSQL en prod/compose, SQLite possible en local/tests
    database_url: str = "postgresql+psycopg2://devsecops:devsecops@db:5432/devsecops"

    # CORS : origines autorisées pour le frontend (séparées par des virgules)
    cors_origins: str = "http://localhost:8080"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

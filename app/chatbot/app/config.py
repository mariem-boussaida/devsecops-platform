"""Configuration du chatbot, lue depuis les variables d'environnement."""
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DevSecOps AI Assistant"
    app_version: str = "1.0.0"
    environment: str = "development"

    # Microservices interrogés par l'agent (lecture seule)
    backend_url: str = "http://backend:8000"
    prometheus_url: str = "http://prometheus:9090"
    http_timeout_seconds: float = 5.0

    # LLM local et GRATUIT : Ollama (modèle open source qui tourne sur le PC, sans clé, sans Internet)
    ollama_url: str = ""  # ex. http://ollama:11434 ; vide = désactivé
    ollama_model: str = "qwen2.5:1.5b"
    ollama_timeout_seconds: float = 180.0

    # LLM en ligne (optionnel, payant) : API Anthropic. Prioritaire si une clé est fournie.
    anthropic_api_key: SecretStr | None = None
    llm_model: str = "claude-opus-5-5"

    # Sans aucun LLM disponible, le chatbot passe en mode "règles" (100 % hors-ligne)
    llm_max_tool_rounds: int = 5

    # Anti-abus : nombre de questions par minute et par adresse IP
    rate_limit_per_minute: int = 20

    cors_origins: str = "http://localhost:8080"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def anthropic_enabled(self) -> bool:
        return bool(self.anthropic_api_key and self.anthropic_api_key.get_secret_value().strip())

    @property
    def ollama_enabled(self) -> bool:
        return bool(self.ollama_url.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()

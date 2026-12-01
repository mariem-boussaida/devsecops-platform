"""Schémas Pydantic : validation stricte des questions (taille, rôles autorisés)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatTurn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(..., min_length=1, max_length=500)
    # Derniers échanges, pour que l'agent comprenne "et celles en haute priorité ?"
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)


class ChatResponse(BaseModel):
    answer: str
    mode: Literal["llm", "rules"]
    # Moteur qui a produit la réponse : ollama (IA locale gratuite), anthropic (Claude) ou rules
    engine: Literal["ollama", "anthropic", "rules"] = "rules"
    # Outils (sources de données) consultés pour construire la réponse
    sources: list[str] = Field(default_factory=list)

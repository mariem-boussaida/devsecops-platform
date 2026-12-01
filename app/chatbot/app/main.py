"""Microservice chatbot : agent IA qui interroge les données des autres microservices."""
import logging
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter
from prometheus_fastapi_instrumentator import Instrumentator

from app.agent import ChatAgent
from app.config import get_settings
from app.datasources import DataSources
from app.schemas import ChatRequest, ChatResponse

logging.basicConfig(level=logging.INFO)
settings = get_settings()

CHAT_QUESTIONS = Counter("chatbot_questions_total", "Questions posées au chatbot", ["engine"])
CHAT_TOOL_CALLS = Counter("chatbot_tool_calls_total", "Sources de données consultées par le chatbot", ["tool"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    sources = DataSources(settings)
    app.state.agent = ChatAgent(settings, sources)
    logging.getLogger(__name__).info("Chatbot démarré, moteur : %s", app.state.agent.engine)
    yield
    sources.close()
    if app.state.agent.ollama is not None:
        app.state.agent.ollama.close()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url=None if settings.environment == "production" else "/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """En-têtes HTTP de sécurité (OWASP)."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Cache-Control"] = "no-store"
    return response


class RateLimiter:
    """Limite simple en mémoire (fenêtre glissante d'une minute) par adresse IP.

    Protège le quota et le coût de l'API LLM contre l'abus. Par réplica : suffisant pour la démo,
    en production on le ferait à l'Ingress (déjà limité à 20 req/s) ou avec Redis.
    """

    def __init__(self, per_minute: int):
        self.per_minute = per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def __call__(self, request: Request) -> None:
        key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > 60:
                hits.popleft()
            if len(hits) >= self.per_minute:
                raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Trop de questions, réessaie dans une minute.")
            hits.append(now)


rate_limit = RateLimiter(settings.rate_limit_per_minute)


@app.get("/health", tags=["health"])
@app.get("/api/chat/health", include_in_schema=False)  # même route, accessible via nginx / l'Ingress
def health(request: Request) -> dict:
    """Liveness probe + moteur utilisé (ollama, anthropic ou rules)."""
    agent = request.app.state.agent
    return {"status": "ok", "version": settings.app_version, "mode": agent.mode, "engine": agent.engine}


@app.post("/api/chat", response_model=ChatResponse, tags=["chat"], dependencies=[Depends(rate_limit)])
def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    # def (et non async def) : FastAPI l'exécute dans un thread, les appels HTTP bloquants ne gèlent pas le serveur
    result = request.app.state.agent.answer(payload)
    CHAT_QUESTIONS.labels(engine=result.engine).inc()
    for tool in result.sources:
        CHAT_TOOL_CALLS.labels(tool=tool).inc()
    return result


Instrumentator(excluded_handlers=["/metrics", "/health", "/api/chat/health"]).instrument(app).expose(app, include_in_schema=False)

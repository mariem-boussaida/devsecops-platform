import os

# Pas de clé API en test : mode règles par défaut, aucun appel réseau réel
os.environ["ENVIRONMENT"] = "test"
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["BACKEND_URL"] = "http://backend.test"
os.environ["PROMETHEUS_URL"] = "http://prometheus.test"

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agent import ChatAgent
from app.config import get_settings
from app.datasources import DataSources
from app.main import app, rate_limit

TASKS = [
    {"id": 1, "title": "Configurer le pipeline", "priority": "high", "done": True, "created_at": "2026-11-01T10:00:00Z"},
    {"id": 2, "title": "Corriger les CVE Starlette", "priority": "high", "done": False, "created_at": "2026-11-02T10:00:00Z"},
    {"id": 3, "title": "Écrire la documentation", "priority": "medium", "done": False, "created_at": "2026-11-03T10:00:00Z"},
    {"id": 4, "title": "Dashboard Grafana", "priority": "low", "done": True, "created_at": "2026-11-04T10:00:00Z"},
]

PROM_VALUES = {
    "max(up": "1",
    "sum(rate(http_requests_total{job=\"backend\"}[5m]))": "2.5",
    "status=\"5xx\"": "0.01",
    "status=\"4xx\"": "0.2",
    "histogram_quantile": "0.12",
}


def fake_services(request: httpx.Request) -> httpx.Response:
    """Simule le backend et Prometheus."""
    host, path = request.url.host, request.url.path
    if host == "backend.test":
        if path == "/api/tasks":
            done = request.url.params.get("done")
            tasks = TASKS if done is None else [t for t in TASKS if str(t["done"]).lower() == done]
            return httpx.Response(200, json=tasks)
        if path == "/health":
            return httpx.Response(200, json={"status": "ok", "version": "1.0.0", "environment": "test"})
        if path == "/ready":
            return httpx.Response(200, json={"status": "ready"})
    if host == "prometheus.test":
        if path == "/api/v1/query":
            q = request.url.params["query"]
            # 5xx/4xx avant la requête totale (plus spécifique)
            for key in ("status=\"5xx\"", "status=\"4xx\"", "histogram_quantile", "max(up"):
                if key in q:
                    return httpx.Response(200, json={"data": {"result": [{"value": [0, PROM_VALUES[key]]}]}})
            return httpx.Response(200, json={"data": {"result": [{"value": [0, "2.5"]}]}})
        if path == "/api/v1/alerts":
            return httpx.Response(200, json={"data": {"alerts": [{
                "labels": {"alertname": "SuspiciousClientErrors", "severity": "warning"},
                "state": "firing",
                "annotations": {"summary": "Pic de requêtes 4xx (possible scan ou attaque)"},
            }]}})
    return httpx.Response(503)


def down_services(_: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("connexion refusée")


@pytest.fixture()
def sources():
    s = DataSources(get_settings(), transport=httpx.MockTransport(fake_services))
    yield s
    s.close()


@pytest.fixture()
def down_sources():
    s = DataSources(get_settings(), transport=httpx.MockTransport(down_services))
    yield s
    s.close()


@pytest.fixture()
def client(sources):
    rate_limit._hits.clear()
    with TestClient(app) as c:
        app.state.agent = ChatAgent(get_settings(), sources)
        yield c

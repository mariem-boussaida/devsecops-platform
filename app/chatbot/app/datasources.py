"""Accès en LECTURE SEULE aux données des microservices.

L'agent IA ne parle jamais directement à la base de données : il passe par les
API existantes (backend FastAPI, Prometheus), comme n'importe quel client.
Les requêtes PromQL sont figées dans une liste blanche : l'utilisateur (ou le LLM)
ne peut pas en envoyer d'arbitraires.
"""
import logging
from collections import Counter
from typing import Any

import httpx

from app.config import Settings

log = logging.getLogger(__name__)

# Liste blanche des métriques exposées à l'agent (même expressions que les alertes Prometheus)
PROMQL = {
    "backend_up": 'max(up{job="backend"})',
    "requests_per_second": 'sum(rate(http_requests_total{job="backend"}[5m]))',
    "error_rate_5xx": (
        'sum(rate(http_requests_total{job="backend", status="5xx"}[5m]))'
        ' / clamp_min(sum(rate(http_requests_total{job="backend"}[5m])), 0.001)'
    ),
    "client_errors_4xx_per_second": 'sum(rate(http_requests_total{job="backend", status="4xx"}[5m]))',
    "latency_p95_seconds": (
        'histogram_quantile(0.95, sum by (le) '
        '(rate(http_request_duration_seconds_bucket{job="backend"}[5m])))'
    ),
}

PRIORITIES = ("low", "medium", "high")


class DataSourceError(Exception):
    """Un microservice est injoignable ou a renvoyé une erreur."""


class DataSources:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        timeout = httpx.Timeout(settings.http_timeout_seconds)
        self._backend = httpx.Client(base_url=settings.backend_url, timeout=timeout, transport=transport)
        self._prom = httpx.Client(base_url=settings.prometheus_url, timeout=timeout, transport=transport)

    def close(self) -> None:
        self._backend.close()
        self._prom.close()

    # ------------------------------------------------------------ backend
    def _get_json(self, client: httpx.Client, path: str, params: dict | None = None) -> Any:
        try:
            r = client.get(path, params=params)
            r.raise_for_status()
            return r.json()
        except (httpx.HTTPError, ValueError) as exc:
            log.warning("Source %s%s indisponible : %s", client.base_url, path, exc)
            raise DataSourceError(f"{client.base_url}{path} indisponible") from exc

    def list_tasks(self, done: bool | None = None, priority: str | None = None) -> list[dict]:
        params: dict[str, Any] = {"limit": 200}
        if done is not None:
            params["done"] = str(done).lower()
        tasks = self._get_json(self._backend, "/api/tasks", params)
        if priority in PRIORITIES:
            tasks = [t for t in tasks if t.get("priority") == priority]
        # On ne renvoie que les champs utiles (moins de tokens, pas de données inutiles)
        return [
            {k: t.get(k) for k in ("id", "title", "priority", "done", "created_at")}
            for t in tasks
        ]

    def task_stats(self) -> dict:
        tasks = self.list_tasks()
        todo = [t for t in tasks if not t["done"]]
        return {
            "total": len(tasks),
            "done": len(tasks) - len(todo),
            "todo": len(todo),
            "completion_rate": round((len(tasks) - len(todo)) / len(tasks), 3) if tasks else 0.0,
            "todo_by_priority": {p: n for p, n in Counter(t["priority"] for t in todo).items()},
            "todo_high_priority": [t["title"] for t in todo if t["priority"] == "high"],
        }

    def backend_health(self) -> dict:
        result: dict[str, Any] = {}
        try:
            result.update(self._get_json(self._backend, "/health"))
        except DataSourceError:
            return {"status": "down", "ready": False}
        try:
            self._get_json(self._backend, "/ready")
            result["ready"] = True
        except DataSourceError:
            result["ready"] = False  # l'API répond mais la base de données non
        return result

    # --------------------------------------------------------- Prometheus
    def _prom_scalar(self, expr: str) -> float | None:
        data = self._get_json(self._prom, "/api/v1/query", {"query": expr})
        results = data.get("data", {}).get("result", [])
        if not results:
            return None
        value = float(results[0]["value"][1])
        return None if value != value else round(value, 4)  # NaN -> None

    def metrics(self) -> dict:
        return {name: self._prom_scalar(expr) for name, expr in PROMQL.items()}

    def active_alerts(self) -> list[dict]:
        data = self._get_json(self._prom, "/api/v1/alerts")
        return [
            {
                "name": a.get("labels", {}).get("alertname"),
                "state": a.get("state"),
                "severity": a.get("labels", {}).get("severity"),
                "summary": a.get("annotations", {}).get("summary"),
            }
            for a in data.get("data", {}).get("alerts", [])
        ]
